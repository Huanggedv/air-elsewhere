const p=await figma.getNodeByIdAsync('0:1');await figma.setCurrentPageAsync(p);
const tokens=$fig.getVarCollection('光雾结构图 / 2026-11-23');const V={};for(const k of ['ink','muted','line','paper','bg','glass','wet','dry','red','amber','paleRed','paleTeal','paleAmber'])V[k]=tokens.getVar(k);
const paint=k=>[{type:'SOLID',color:V[k]}];const font=s=>({family:'Noto Sans SC',style:s});
function text(p,x,y,w,s,size=25,color='ink',bold=false){return p.text({name:s.slice(0,48),x,y,width:w,characters:s,fontName:font(bold?'Bold':'Regular'),fontSize:size,lineHeight:{unit:'PIXELS',value:size*1.5},textAutoResize:'HEIGHT',fills:paint(color)});}
function rect(p,x,y,w,h,fill='paper',stroke='line',r=0){return p.rectangle({name:'结构 / '+fill,x,y,width:w,height:h,fills:fill?paint(fill):[],strokes:stroke?paint(stroke):[],strokeWeight:2,cornerRadius:r});}
function path(p,pts,color='ink',weight=3,closed=false,fill=null,dash=false){const x=Math.min(...pts.map(a=>a[0])),y=Math.min(...pts.map(a=>a[1]));return p.vector({name:'路径 / '+color,x,y,vectorPaths:[{windingRule:'NONZERO',data:pts.map((a,i)=>(i?'L':'M')+(a[0]-x)+' '+(a[1]-y)).join(' ')+(closed?' Z':'')}],fills:fill?paint(fill):[],strokes:paint(color),strokeWeight:weight,...(dash?{dashPattern:[9,7]}:{})});}
function arrow(p,pts,color='ink',w=3,dash=false){path(p,pts,color,w,false,null,dash);const a=pts.at(-2),b=pts.at(-1),d=Math.atan2(b[1]-a[1],b[0]-a[0]);path(p,[[b[0]-13*Math.cos(d-.48),b[1]-13*Math.sin(d-.48)],b,[b[0]-13*Math.cos(d+.48),b[1]-13*Math.sin(d+.48)]],color,w);}
function circle(p,x,y,d=16,fill='paper',stroke='ink'){return p.ellipse({name:'孔 / '+d,x:x-d/2,y:y-d/2,width:d,height:d,fills:paint(fill),strokes:paint(stroke),strokeWeight:2});}
function note(p,x,y,w,title,body,color='ink'){text(p,x,y,w,title,29,color,true);text(p,x,y+49,w,body,25,'muted');}
function board(name,title,sub){const b=$fig.autoLayout({name,layoutMode:'VERTICAL',width:2200,height:1800,paddingTop:40,paddingBottom:40,paddingLeft:52,paddingRight:52,itemSpacing:16,fills:paint('paper')});text(b,0,0,2096,title,44,'ink',true);text(b,0,0,2096,sub,25,'muted');const c=b.frame({name:'可编辑正投影与局部剖面',width:2096,height:1480,layoutMode:'NONE',fills:[],clipsContent:false});return {b,c};}
const bolt=$fig.component({name:'装配图 / M3贯穿螺丝侧视符号',x:4600,y:21800,width:44,height:152,layoutMode:'NONE',fills:[]});
rect(bolt,0,0,44,24,'ink',null,3);rect(bolt,10,24,24,128,'muted',null);path(bolt,[[5,12],[39,12]],'paper',2);
const root=$fig.autoLayout({name:'24–25 打印件怎么装 / 舵机耳朵与方轴夹环',x:0,y:21800,width:4460,height:1800,layoutMode:'HORIZONTAL',itemSpacing:60,fills:paint('bg')});
const aa=board('24 舵机座与耳朵压条 / 位置、俯视、剖面','24 / 舵机座和耳朵压条，到底怎样安装？','对应STL：01托座＋02压条×2。颜色只为识别；位置示意与局部剖面结合，舵机耳厚及输出轴偏置待实物确认。');root.append(aa.b);const A=aa.c;
text(A,35,10,970,'A / 装在城市顶盖里面，输出轴朝下',28,'ink',true);
rect(A,75,120,840,220,'ink',null,7);text(A,95,135,340,'黑色顶部外壳 / 局部剖开',21,'paper');rect(A,330,170,460,162,'paper','line');
rect(A,460,190,180,116,'bg','muted',3);text(A,486,213,150,'MG90S\n机身在上方',23,'ink',true);
rect(A,429,302,31,14,'amber','amber');rect(A,640,302,31,14,'amber','amber');
rect(A,420,289,44,13,'paleRed','red');rect(A,636,289,44,13,'paleRed','red');
rect(A,350,316,110,18,'paleTeal','dry');rect(A,640,316,110,18,'paleTeal','dry');
rect(A,518,307,38,45,'muted','muted');rect(A,526,352,22,160,'ink',null);rect(A,510,367,54,10,'ink',null);
rect(A,75,340,840,285,'glass','wet');rect(A,526,340,22,172,'ink',null);
text(A,105,374,310,'下方是雾与镜片展示仓',24,'wet');text(A,550,465,285,'向下接传动结构\n不把托座挂在转轴上',23,'muted');
arrow(A,[[260,495],[290,405],[396,328]],'dry',3);text(A,95,512,800,'01托座以后螺接在顶盖内的支撑梁上；\n完整顶盖和支撑梁尚未建模，不能直接粘在玻璃上。',25,'dry',true);
arrow(A,[[756,270],[666,306]],'amber',2);text(A,725,210,180,'黄色＝原本的\n舵机耳朵',21,'amber',true);

text(A,1030,10,1010,'B / 俯视：一根压左耳，一根压右耳',28,'ink',true);
const s=9,cx=1410,cy=330;const xy=(x,y)=>[cx+x*s,cy-y*s];
rect(A,cx-28*s,cy-18*s,56*s,36*s,'paleTeal','dry',4);
rect(A,cx-12*s,cy-6.6*s,24*s,13.2*s,'paper','line');rect(A,cx-4*s,cy-18*s,8*s,11.5*s,'paper',null);
for(const x of [-24,24])for(const y of [-14,14]){const q=xy(x,y);circle(A,q[0],q[1],3.4*s,'paper','dry');}
rect(A,cx-16.25*s,cy-6.2*s,4.85*s,12.4*s,'paleAmber','amber');rect(A,cx+11.4*s,cy-6.2*s,4.85*s,12.4*s,'paleAmber','amber');
rect(A,cx-11.4*s,cy-6.2*s,22.8*s,12.4*s,'bg','muted');text(A,cx-85,cy-22,175,'舵机机身',22,'ink',true);
for(const x of [-15.5,15.5]){const z=rect(A,cx+(x-3.75)*s,cy-15*s,7.5*s,30*s,'paleRed','red');z.set({opacity:.65});for(const y of [-11,11]){const q=xy(x,y);circle(A,q[0],q[1],3.4*s,'paper','red');}}
text(A,1155,505,520,'02压条孔距22mm；01上的四孔为31×22mm。',21,'muted');
note(A,1720,150,335,'螺丝在耳朵前后','红色四孔：穿压条和托座，\n不穿舵机原来的小耳孔。','red');
note(A,1720,360,335,'绿色四孔另有用途','托座外侧四孔：\n以后连接顶盖支撑梁。','dry');
text(A,1030,570,1000,'压条内边到22.8mm标称机身，每侧只有约0.35mm；\n实物版本或打印误差较大时，需修正压条/开口，不能硬压机身。',24,'amber');
path(A,[[35,710],[2055,710]],'line',2);
text(A,35,750,1000,'C / 沿一根压条的长方向剖开看',28,'ink',true);
text(A,70,805,900,'中间夹耳朵；两端螺丝向下穿过托座，再用螺母锁住。',24,'muted');
rect(A,150,1200,650,32,'paleTeal','dry');rect(A,400.4,1180,99.2,20,'paleAmber','amber');rect(A,330,1154.4,240,25.6,'paleRed','red');
for(const x of [362,538]){rect(A,x-13.6,1154,27.2,79,'paper',null);A.append($fig.instance(bolt,{name:'M3×16贯穿压条及托座',x:x-22,y:1130.4}));path(A,[[x-23,1234],[x+23,1234],[x+27,1244],[x+23,1254],[x-23,1254],[x-27,1244]],'ink',2,true,'muted');}
text(A,85,920,420,'侧剖面只画一只耳朵；\n耳厚t为示意，实际还没量。',24,'muted');
text(A,670,1080,300,'02 压条',25,'red',true);arrow(A,[[695,1125],[568,1164]],'red',2);
text(A,670,1145,300,'舵机原有耳朵',25,'amber',true);arrow(A,[[680,1184],[499,1190]],'amber',2);
text(A,670,1220,300,'01 托座',25,'dry',true);arrow(A,[[680,1256],[610,1217]],'dry',2);
text(A,230,1325,730,'同样的结构做左右两组：压条2根、M3×16螺丝4颗、螺母4颗。',23,'ink',true);
note(A,1060,765,970,'装配顺序：先放舵机，再放压条','① 01托座先固定到试验板/夹具，留出底面装螺母的空间。\n② 输出轴朝下；两只安装耳落在托座支承面上。\n③ 左右各放一根02压条，四颗螺丝交替轻拧，固定到不晃即可。');
note(A,1060,1015,970,'你觉得繁琐是有原因的：这是试夹方案','它用四颗M3，目的是先避开未知的原耳孔尺寸。\n如果实物原耳孔能用原配小螺丝直接固定，最终可以省掉02压条，\n改成直接锁耳朵；这一步要看实物孔位和螺丝，不能先承诺。','amber');
note(A,1060,1260,970,'托座试打能验证什么？','检查机身能否放入、耳朵是否落稳、压条是否压到机壳。\n它还不能验证最终顶盖连接强度、输出轴同轴度和整机运行。','dry');

const bb=board('25 方轴夹环与镜片托盘 / 拆解及孔位','25 / 两半夹环夹的是方轴，镜片贴在托盘上','对应STL：03前半环、04后半环、05托盘、06方轴、07轴颈插座、08试转座。前/后是相对镜片命名；方向可整体绕轴调整。');root.append(bb.b);const B=bb.c;
text(B,35,10,1240,'A / 从上往下看：把零件沿前后方向拆开',28,'ink',true);
// Top cross-section at clamp mid-height: Y runs horizontally, X vertically.
rect(B,130,220,80,300,'paleAmber','amber');rect(B,172,328,40,84,'paper','amber');
rect(B,380,330,80,80,'ink',null);
rect(B,650,220,90,300,'paleTeal','dry');rect(B,738,300,62,140,'paleTeal','dry');rect(B,648,328,40,84,'paper','dry');
rect(B,1030,98,50,544,'glass','wet');rect(B,1090,116,10.2,508,'muted',null);
text(B,80,100,280,'04 后半环',26,'amber',true);text(B,328,210,230,'06 方轴\n8×8mm',26,'ink',true);text(B,624,100,340,'03 前半环\n凸台朝向托盘',26,'dry',true);
text(B,958,10,320,'05 托盘',26,'wet',true);text(B,1120,390,150,'镜片\n贴上去',24,'muted',true);
for(const y of [270,470])path(B,[[115,y],[850,y]],'muted',2,false,null,true);
arrow(B,[[555,370],[608,370]],'dry',4);arrow(B,[[308,370],[252,370]],'amber',4);arrow(B,[[870,370],[991,370]],'wet',4);
text(B,70,665,1160,'两侧凹口合起来围住方轴，M3×20左右各一颗，把03和04拉紧。\n这里画的是俯视横截面；接托盘的M3×12位于上下两个高度，见右图。',25,'ink',true);
text(B,1330,10,720,'B / 03正面：四个孔，两种用途',28,'ink',true);
rect(B,1490,170,300,240,'bg','line');rect(B,1570,170,140,240,'paleTeal','dry');
for(const x of [1540,1740])circle(B,x,290,34,'paper','amber');for(const y of [220,360])circle(B,1640,y,34,'paper','red');
text(B,1330,458,710,'左右两孔 → M3×20 → 合拢两半夹环\n中间上下两孔 → M3×12 → 连接05托盘',25,'ink',true);
path(B,[[1815,220],[1830,220],[1830,360],[1815,360]],'red',2);text(B,1840,260,200,'上下孔距\n14mm',22,'red',true);
path(B,[[1540,435],[1740,435]],'amber',2);text(B,1505,520,480,'左右夹紧孔距20mm',23,'amber',true);
text(B,1330,595,710,'先把两颗连接螺母装入03内部，再装托盘；\n别先把03/04夹上轴，否则内部螺母难放。',24,'muted');
path(B,[[35,780],[2055,780]],'line',2);
text(B,35,820,1210,'C / 合拢后：夹环抱轴，托盘朝外，镜片在最外面',28,'ink',true);
const yc=1165;
rect(B,378,yc-150,80,300,'paleAmber','amber');rect(B,420,yc-42,40,84,'paper','amber');
rect(B,462,yc-150,90,300,'paleTeal','dry');rect(B,550,yc-70,62,140,'paleTeal','dry');rect(B,460,yc-42,40,84,'paper','dry');
rect(B,420,yc-40,80,80,'ink',null);rect(B,612,yc-272,50,544,'glass','wet');rect(B,670,yc-254,10.2,508,'muted',null);
text(B,65,970,260,'夹紧后保留分缝\nCAD基准约0.4mm',23,'muted');arrow(B,[[290,1040],[460,1050]],'muted',2);
text(B,740,1000,450,'03中央凸台接05背面；\n先锁螺丝，再贴镜片。',25,'dry',true);arrow(B,[[752,1084],[613,1100]],'dry',2);
text(B,740,1240,450,'镜片不进夹环，\n也不被M3螺丝夹住。',26,'ink',true);arrow(B,[[750,1230],[682,1200]],'muted',2);
text(B,105,1410,1050,'夹环调好高度后锁紧；松开后可沿方轴移动。图中分缝和层次为解释放大。',22,'muted');
note(B,1330,820,720,'这些零件真正的连接顺序','镜片 → 背胶贴05托盘 → M3×12接03 →\n03与04夹住06方轴 → 整套随方轴转动。','dry');
note(B,1330,1035,720,'06短轴不仅是“试一下孔径”','它同时测试夹环能否夹紧、不往下滑，\n以及方轴插入07后，能否在08里手动试转。\n90mm只是短样，还没有做最终舵盘连接。');
note(B,1330,1250,720,'你看懂的07、08关系是对的','06插进07的方孔到底12mm；\n07的细圆轴颈向下插入08，宽肩落在凸台承重。\n先手转，不用舵机硬带尚未确认的连接。','wet');
await $fig.done();
const rn=root.node;const all=rn.query('*').toArray();const count={};for(const n of all)count[n.type]=(count[n.type]||0)+1;
const bounds=[];for(const cn of [A.node,B.node])for(const n of cn.children){if(n.x<0||n.y<0||n.x+n.width>cn.width+1||n.y+n.height>cn.height+1)bounds.push({id:n.id,name:n.name,x:n.x,y:n.y,w:n.width,h:n.height});}
return {root:rn.id,boards:[aa.b.node.id,bb.b.node.id],canvases:[A.node.id,B.node.id],descendants:all.length,counts:count,bounds,imageFills:all.filter(n=>'fills' in n&&Array.isArray(n.fills)&&n.fills.some(f=>f.type==='IMAGE')).map(n=>n.id),wrongFonts:all.filter(n=>n.type==='TEXT'&&typeof n.fontName==='object'&&n.fontName.family!=='Noto Sans SC').map(n=>n.id)};
