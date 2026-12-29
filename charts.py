"""Chart rendering for the dashboard."""
import base64, io
import matplotlib
matplotlib.use("Agg")
import seaborn as sns
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter
from filters import category_columns, numeric_columns

PALETTE = ["#5267e8", "#13a89e", "#f2a65a", "#e46b83", "#9b83d5", "#6c9bd2", "#9aa7b8"]
sns.set_theme(style="whitegrid", palette=PALETTE, font="DejaVu Sans",
              rc={"axes.facecolor":"#ffffff","figure.facecolor":"#ffffff",
                  "grid.color":"#edf0f5","axes.edgecolor":"#e4e8f0",
                  "axes.labelcolor":"#687386","text.color":"#202a3b"})
MIN_GROUP, SAMPLE_SIZE = 30, 4000

def pretty(col):
    names = {"adr":"Average Daily Rate","is_canceled":"Cancelled (1 = yes)",
             "is_canceled_label":"Cancelled","lead_time":"Lead Time (days)"}
    return names.get(col, col.replace("_"," ").title())

def thousands(ax, axis="y"):
    target = ax.yaxis if axis == "y" else ax.xaxis
    target.set_major_formatter(FuncFormatter(lambda v,_: f"{v:,.0f}"))

def top_values(df,col,n):
    s=df[col].astype(str); top=s.value_counts().index[:n]
    return s.where(s.isin(top),"Other")

def ordered(values):
    return sorted(values.unique(), key=lambda v:(v=="Other",v))

def sample(df):
    return df.sample(min(len(df),SAMPLE_SIZE),random_state=1)

def style(ax):
    ax.spines[["top","right","left"]].set_visible(False)
    ax.spines["bottom"].set_color("#e4e8f0")
    ax.tick_params(colors="#7b8494", labelsize=8)
    ax.title.set_color("#202a3b")
    ax.title.set_fontweight("bold")
    ax.title.set_fontsize(11)
    ax.xaxis.label.set_color("#687386"); ax.yaxis.label.set_color("#687386")

def pie_chart(ax,df,o):
    counts=top_values(df,o["category"],5).value_counts()
    wedges,_,_=ax.pie(counts,colors=PALETTE,startangle=90,pctdistance=.8,
        autopct=lambda p:f"{p:.0f}%" if p>=4 else "",
        textprops={"color":"white","fontweight":"bold","fontsize":9},
        wedgeprops={"width":.42,"edgecolor":"white","linewidth":2})
    ax.legend(wedges,counts.index,title=pretty(o["category"]),loc="center left",
              bbox_to_anchor=(.92,.5),frameon=False,fontsize=8)
    ax.set_title(f"Booking mix by {pretty(o['category'])}",loc="left",pad=16)

def histogram(ax,df,o):
    col=o["number"]; data=df[col]; limit=data.quantile(.99)
    sns.histplot(data[data<=limit] if limit>data.min() else data,bins=30,color=PALETTE[0],ax=ax)
    ax.set(title=f"Distribution of {pretty(col)}",xlabel=pretty(col),ylabel="Bookings"); thousands(ax)

def monthly_counts(df,date_col,group):
    keys=[df[date_col].dt.to_period("M").dt.to_timestamp()]
    if group:
        keys.append(top_values(df,group,5))
        table=df.groupby(keys).size().unstack(fill_value=0)
        return table[ordered(keys[1])]
    return df.groupby(keys).size().to_frame("Bookings")

def line_chart(ax,df,o):
    table=monthly_counts(df,o["date"],o.get("group"))
    for i,col in enumerate(table.columns):
        ax.plot(table.index,table[col],marker="o",ms=3,lw=2,label=col,color=PALETTE[i%len(PALETTE)])
    ax.legend(frameon=False,ncol=2,fontsize=8); ax.set(title="Booking trend over time",xlabel="Month",ylabel="Bookings")
    ax.tick_params(axis="x",rotation=35); thousands(ax)

def area_chart(ax,df,o):
    table=monthly_counts(df,o["date"],o.get("group")).cumsum()
    ax.stackplot(table.index,table.T.values,labels=table.columns,colors=PALETTE,alpha=.82)
    ax.legend(loc="upper left",frameon=False,ncol=2,fontsize=8)
    ax.set(title="Cumulative bookings",xlabel="Month",ylabel="Bookings to date")
    ax.tick_params(axis="x",rotation=35); thousands(ax)

def bar_chart(ax,df,o):
    cat,val=o["category"],o["number"]; groups=df.groupby(top_values(df,cat,8))[val]
    means,sizes=groups.mean(),groups.size()
    if (sizes>=MIN_GROUP).any(): means=means[sizes>=MIN_GROUP]
    means=means.sort_values()
    is_rate=set(df[val].dropna().unique())<={0,1}
    if is_rate: means*=100
    bars=ax.barh(means.index,means.values,color=PALETTE[0],height=.62)
    ax.bar_label(bars,fmt="%.0f%%" if is_rate else "%.1f",padding=4,fontsize=8,color="#526071")
    ax.margins(x=.16)
    label="Cancellation rate (%)" if val=="is_canceled" else f"Average {pretty(val)}"
    ax.set(title=f"{label} by {pretty(cat)}",xlabel=label,ylabel=""); 

def scatter_plot(ax,df,o):
    x,y=o["x"],o["y"]; data=sample(df)
    hue=top_values(data,o["group"],4) if o.get("group") else None
    sns.scatterplot(x=data[x],y=data[y],hue=hue,hue_order=None if hue is None else ordered(hue),
                    s=18,alpha=.48,edgecolor=None,ax=ax,palette=PALETTE)
    ax.set(title=f"{pretty(y)} vs {pretty(x)}",xlabel=pretty(x),ylabel=pretty(y))

def box_plot(ax,df,o):
    cat,val=o["category"],o["number"]; groups=top_values(df,cat,6)
    sns.boxplot(x=groups,y=df[val],hue=groups,order=ordered(groups),hue_order=ordered(groups),
                legend=False,fliersize=1.5,width=.58,ax=ax,palette=PALETTE)
    ax.set(title=f"{pretty(val)} across {pretty(cat)}",xlabel="",ylabel=pretty(val))
    ax.tick_params(axis="x",rotation=22)

def heatmap(ax,df,o):
    cols=numeric_columns(df)
    if len(cols)<2: raise ValueError("Not enough numeric columns for a correlation heatmap.")
    corr=df[cols].corr()
    sns.heatmap(corr,cmap="vlag",vmin=-1,vmax=1,center=0,annot=True,fmt=".1f",
                annot_kws={"size":7},linewidths=.5,cbar_kws={"label":"Correlation"},ax=ax)
    labels=[pretty(c) for c in corr.columns]
    ax.set_xticklabels(labels,rotation=55,ha="right",fontsize=8)
    ax.set_yticklabels(labels,rotation=0,fontsize=8)
    ax.set(title="Correlation between numerical fields",xlabel="",ylabel="")

def count_plot(ax,df,o):
    cat=o["category"]; values=top_values(df,cat,7)
    hue=top_values(df,o["group"],4) if o.get("group") else None
    sns.countplot(x=values,hue=hue,hue_order=None if hue is None else ordered(hue),
        order=values.value_counts().index,ax=ax,**({} if hue is not None else {"color":PALETTE[0]}))
    ax.set(title=f"Bookings by {pretty(cat)}",xlabel="",ylabel="Bookings")
    ax.tick_params(axis="x",rotation=22); thousands(ax)

def violin_plot(ax,df,o):
    cat,val=o["category"],o["number"]; data=sample(df); groups=top_values(data,cat,5)
    sns.violinplot(x=groups,y=data[val],hue=groups,order=ordered(groups),
        hue_order=ordered(groups),legend=False,cut=0,ax=ax,palette=PALETTE)
    ax.set(title=f"{pretty(val)} distribution by {pretty(cat)}",xlabel="",ylabel=pretty(val))

CHARTS={
 "line":("Trends over time",line_chart,(9,4.8),{"group":"category?"}),
 "area":("Trends over time",area_chart,(9,4.8),{"group":"category?"}),
 "pie":("Categories",pie_chart,(9,4.8),{"category":"category"}),
 "count":("Categories",count_plot,(9,4.8),{"category":"category","group":"category?"}),
 "bar":("Categories",bar_chart,(9,4.8),{"category":"category","number":"number"}),
 "histogram":("Distributions",histogram,(9,4.8),{"number":"number"}),
 "box":("Distributions",box_plot,(9,4.8),{"category":"category","number":"number"}),
 "violin":("Distributions",violin_plot,(9,4.8),{"category":"category","number":"number"}),
 "scatter":("Relationships",scatter_plot,(9,4.8),{"x":"number","y":"number","group":"category?"}),
 "heatmap":("Relationships",heatmap,(10,8),{})
}
DEFAULTS={
 "line":{"group":"hotel"},"area":{"group":"hotel"},"pie":{"category":"market_segment"},
 "count":{"category":"customer_type","group":"hotel"},"bar":{"category":"market_segment","number":"is_canceled"},
 "histogram":{"number":"adr"},"box":{"category":"hotel","number":"adr"},
 "violin":{"category":"is_canceled_label","number":"lead_time"},
 "scatter":{"x":"lead_time","y":"adr","group":"hotel"},"heatmap":{}
}
def resolve_options(df,name,chosen):
    numbers,cats=numeric_columns(df),category_columns(df); result={}
    for i,(option,kind) in enumerate(CHARTS[name][3].items()):
        valid=numbers if kind=="number" else cats
        value=chosen.get(option,DEFAULTS[name].get(option))
        if kind=="category?" and value in ("",None): result[option]=None
        elif value in df.columns and (value in numbers if kind=="number" else value in df): result[option]=value
        else: result[option]=valid[min(i,len(valid)-1)] if valid else None
    return result
def render(name,df,date_col,chosen):
    _,func,size,_=CHARTS[name]
    if df.empty: return {"message":"No bookings match the selected filters."}
    if name in ("line","area") and not date_col: return {"message":"This dataset has no date column."}
    try:
        options=resolve_options(df,name,chosen); options["date"]=date_col
        fig=Figure(figsize=size,layout="constrained")
        ax=fig.subplots(); func(ax,df,options); style(ax)
        buffer=io.BytesIO(); fig.savefig(buffer,format="png",dpi=125,facecolor="white")
        return {"image":base64.b64encode(buffer.getvalue()).decode()}
    except (ValueError,KeyError,TypeError,IndexError) as error:
        return {"message":f"Chart unavailable: {error}"}
