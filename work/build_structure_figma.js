const page=await figma.getNodeByIdAsync('0:1');
await figma.setCurrentPageAsync(page);
const tokens=$fig.varCollection({name:'光雾结构图 / 2026-11-23',modes:['Light']});
const colors={ink:'#273540',muted:'#637482',line:'#AABBC8',paper:'#FFFFFF',bg:'#F4F7F9',glass:'#EBF3F7',wet:'#4C8DAC',dry:'#168585',red:'#CC454B',amber:'#A86A1B',paleRed:'#FAECEC',paleTeal:'#E6F3F1',paleAmber:'#FFF3DE'};
const V={};for(const [k,v] of Object.entries(colors))V[k]=tokens.colorVar({name:k,values:{Light:v},scopes:['FRAME_FILL','SHAPE_FILL','TEXT_FILL','STROKE_COLOR']});
const paint=k=>[{type:'SOLID',color:V[k]}];
const font=style=>({family:'Noto Sans SC',style});
function text(p,x,y,w,s,size=24,color='ink',bold=false){return p.text({name:s.slice(0,45),x,y,width:w,characters:s,fontName:font(bold?'Bold':'Regular'),fontSize:size,lineHeight:{unit:'PIXELS',value:size*1.5},textAutoResize:'HEIGHT',fills:paint(color)});}
function rect(p,x,y,w,h,fill='paper',stroke='line',r=0){return p.rectangle({name:'结构 / '+fill,x,y,width:w,height:h,fills:fill?paint(fill):[],strokes:stroke?paint(stroke):[],strokeWeight:2,cornerRadius:r});}
function path(p,pts,color='ink',weight=3,closed=false,fill=null,dash=false){let minX=Math.min(...pts.map(t=>t[0])),minY=Math.min(...pts.map(t=>t[1]));let data=pts.map((t,i)=>(i?'L':'M')+(t[0]-minX)+' '+(t[1]-minY)).join(' ')+(closed?' Z':'');return p.vector({name:'路径 / '+color,x:minX,y:minY,vectorPaths:[{windingRule:'NONZERO',data}],fills:fill?paint(fill):[],strokes:paint(color),strokeWeight:weight,...(dash?{dashPattern:[9,7]}:{})});}
function arrow(p,pts,color='ink',w=3,dash=false){path(p,pts,color,w,false,null,dash);let a=pts[pts.length-2],b=pts.at(-1),d=Math.atan2(b[1]-a[1],b[0]-a[0]);path(p,[[b[0]-13*Math.cos(d-0.48),b[1]-13*Math.sin(d-0.48)],b,[b[0]-13*Math.cos(d+0.48),b[1]-13*Math.sin(d+0.48)]],color,w);}
function circle(p,x,y,d=16,fill='paper',stroke='ink'){return p.ellipse({name:'孔 / 定位点',x:x-d/2,y:y-d/2,width:d,height:d,fills:paint(fill),strokes:paint(stroke),strokeWeight:2});}
function note(p,x,y,w,title,body,color='ink'){text(p,x,y,w,title,28,color,true);text(p,x,y+48,w,body,23,'muted');}
function dim(p,x1,y1,x2,y2,label){path(p,[[x1,y1],[x2,y2]],'muted',1.5);if(y1===y2){path(p,[[x1,y1-8],[x1,y1+8]],'muted',1.5);path(p,[[x2,y2-8],[x2,y2+8]],'muted',1.5);text(p,(x1+x2)/2-180,y1-46,360,label,22,'muted');}else{text(p,x1+14,(y1+y2)/2-20,190,label,22,'muted');}}
const master=$fig.frame({name:'20–23 顶部机构与完整装配结构图 / 可编辑',x:0,y:18000,width:4460,height:3460,fills:paint('bg'),clipsContent:false});
function board(name,x,y,title,sub){const b=$fig.autoLayout({name,x,y,width:2200,height:1700,layoutMode:'VERTICAL',layoutSizingHorizontal:'FIXED',layoutSizingVertical:'FIXED',paddingTop:48,paddingBottom:36,paddingLeft:52,paddingRight:52,itemSpacing:18,fills:paint('paper'),clipsContent:false});master.append(b);b.text({name:title,characters:title,fontName:font('Bold'),fontSize:48,lineHeight:{unit:'PIXELS',value:65},fills:paint('ink')});b.text({characters:sub,fontName:font('Regular'),fontSize:23,lineHeight:{unit:'PIXELS',value:35},width:2096,textAutoResize:'HEIGHT',fills:paint('muted')});const c=$fig.frame({name:'可编辑结构图层',width:2096,height:1400,fills:[],clipsContent:false});b.append(c);return {b,c};}
const boards=[];
// Shared native symbol: laser PCB, head and connector space. No flattened artwork.
const laser=$fig.component({name:'结构符号 / KY-008示意（非尺寸图）',x:4600,y:18000,width:88,height:60,fills:[],clipsContent:false});
rect(laser,8,17,61,30,'dry','dry',3);rect(laser,64,24,24,16,'amber','amber',3);for(let i=0;i<3;i++)rect(laser,0,21+i*9,13,3,'ink',null);circle(laser,26,31,6,'paper','paper');
function laserAt(p,x,y,rotation=0){p.append($fig.instance(laser,{x,y,rotation,name:'KY-008 / 可调整位置'}));}
function mirror(p,x,y,w=145,h=120){path(p,[[x+20,y],[x+w,y+15],[x+w-20,y+h],[x,y+h-15]],'ink',3,true,'glass');path(p,[[x+28,y+20],[x+w-24,y+33]],'line',2);path(p,[[x+22,y+90],[x+w-31,y+45]],'line',2);rect(p,x+w/2-13,y+h/2-12,28,25,'ink','ink',2);}

{
 const {b,c}=board('20 总体正剖 / 顶部错层机构',0,0,'01 / 从外观，到实际能装配的结构','推荐方案：黑色错层顶部＋两个可调顶部激光位。所有毫米尺寸均区分已知规格与设计预留；本页不是加工图。');boards.push(b);
 text(c,65,10,1100,'A—A 正面剖视 / 线束沿后侧走，不经过转轴',29,'ink',true);
 rect(c,140,285,1020,500,'glass','wet');rect(c,140,795,1020,305,'bg','ink',8);
 // Roof stepped elevations
 rect(c,140,185,305,90,'bg','ink',5);rect(c,450,110,365,165,'bg','ink',5);rect(c,820,165,340,110,'bg','ink',5);
 rect(c,130,275,1040,10,'ink','ink');
 text(c,170,198,245,'L1 可调激光舱',24,'red',true);text(c,852,180,275,'L2 可调激光舱',24,'red',true);
 rect(c,565,140,110,90,'dry','dry',4);rect(c,537,218,165,13,'ink','ink');circle(c,550,224,9);circle(c,688,224,9);rect(c,600,230,40,39,'ink','ink',3);
 text(c,470,118,80,'MG90S',19,'ink',true);
 rect(c,605,285,24,447,'ink','ink');
 mirror(c,573,345,145,120);mirror(c,590,485,145,120);mirror(c,562,625,145,120);
 rect(c,585,745,64,25,'bg','ink',4);rect(c,600,732,34,15,'dry','dry');
 rect(c,145,781,1010,12,'paper','ink');
 laserAt(c,275,222,-20);laserAt(c,925,213,20);
 rect(c,345,273,80,12,'glass','wet');rect(c,896,273,80,12,'glass','wet');
 arrow(c,[[369,270],[635,390]],'red',3,true);arrow(c,[[940,265],[657,540]],'red',3,true);
 text(c,185,302,340,'透明小窗：不能用磨砂板',20,'wet');
 path(c,[[180,730],[300,706],[415,735],[520,713],[712,724],[860,710],[1085,730]],'wet',2,false,null,true);
 text(c,170,655,320,'雾区：凝露与回水需管理',22,'wet');
 // Base zones
 rect(c,165,845,260,205,'paleTeal','dry',5);text(c,185,860,230,'干区 / 可拆托盘',24,'dry',true);rect(c,190,925,100,65,'paper','dry',3);text(c,200,940,85,'ESP32',20,'dry',true);text(c,305,925,95,'供电\n分支',21,'dry');
 rect(c,475,848,335,202,'paper','line',4);rect(c,515,1005,253,14,'red','red');text(c,515,1025,260,'80×80 LED 灯板',21,'red');arrow(c,[[550,996],[550,830]],'red',2,true);arrow(c,[[730,996],[730,830]],'red',2,true);dim(c,789,820,789,1000,'30/40/50\n可调间距');
 rect(c,855,845,280,205,'glass','wet',5);rect(c,883,925,215,105,'glass','wet',6);path(c,[[893,961],[1088,961]],'wet',3);rect(c,955,985,75,26,'bg','ink',5);text(c,875,862,240,'独立水盒 / 后抽出',23,'wet',true);arrow(c,[[1073,930],[1073,810],[1073,757]],'wet',4);text(c,923,1035,185,'雾化头 Ø46',20,'wet');
 rect(c,1188,225,33,835,'paleTeal','dry',3);arrow(c,[[1070,213],[1203,213],[1203,1065],[420,1065],[420,987]],'dry',5);text(c,1050,1115,240,'后侧外置可拆线槽',22,'dry');
 dim(c,140,1180,1160,1180,'透明长板宽 304.8（已知标称）');dim(c,80,285,80,785,'152.4');
 note(c,1290,80,740,'顶部不是一个实心黑块','错层外罩可拆；内部平整隔雾顶板承接机构。\n中央舵机输出轴向下，两个安装耳固定到支架。');
 note(c,1290,280,740,'光从顶部斜向下：可以','两个红色虚线是入射方向示意。透明小窗隔雾；\n窗口、模块位置和俯仰角均可调整。','red');
 note(c,1290,490,740,'“雾”和“电路”不共用一个空腔','展示仓下方有接水／导流结构。水盒独立，\n送雾接口与干区隔开；适配器放盒外。','wet');
 note(c,1290,700,740,'承重路径：镜片 → 轴 → 底部轴座','轴座下方支撑梁连接到底座结构。舵机只传扭矩；\n不让镜片重量全挂在舵机轴上。','dry');
 note(c,1290,910,740,'外廓预留，不能照效果图薄度做','底座约90–100高；顶部按40–50高开始排布。\n最终高度由水盒、舵盘和操作空间共同决定。','amber');
 rect(c,1280,1130,760,172,'paleAmber',null,8);text(c,1305,1150,710,'图纸状态 / 设计审查版',26,'amber',true);text(c,1305,1200,710,'尚未完成实物配合、湿区试漏及反射光路验证。\n本组图用于确定布局，不作为可直接打印的STL。',23,'amber');
}

{
 const {b,c}=board('21 顶部俯视与出光口 / 两斜射一可选',2260,0,'02 / 顶部怎么藏：位置、角度、窗口一起留','至少两个顶部斜射位；第三个近竖直射位为可选。目标与镜面法线需实物调试，不把示意射线当成已验证光路。');boards.push(b);
 text(c,55,8,1120,'俯视 / 拿掉错层外罩，保留隔雾内顶板',29,'ink',true);
 rect(c,115,120,1100,650,'bg','ink',8);rect(c,140,145,1050,600,'glass','wet',4);
 text(c,500,75,540,'后侧 / 线槽出口与可拔插接头',23,'dry',true);
 rect(c,159,170,1010,36,'paleTeal','dry',3);arrow(c,[[230,186],[1130,186],[1237,186],[1237,770]],'dry',4);
 rect(c,535,295,265,215,'paleTeal','dry',6);text(c,565,315,225,'中央舵机支架',25,'dry',true);rect(c,602,385,140,62,'dry','dry',3);rect(c,578,401,24,28,'ink','ink');rect(c,742,401,24,28,'ink','ink');circle(c,672,420,36,'paper','ink');text(c,561,462,235,'输出轴投影 / 转轴中心',20,'dry');
 // travel rails and sliders
 rect(c,190,243,255,13,'paper','ink',6);rect(c,190,282,255,13,'paper','ink',6);rect(c,225,223,140,92,'paleRed','red',4);laserAt(c,246,240,-12);rect(c,267,320,115,69,'glass','wet',4);text(c,183,403,315,'L1 / 左前部斜射',25,'red',true);arrow(c,[[330,360],[635,442]],'red',3,true);
 rect(c,850,243,255,13,'paper','ink',6);rect(c,850,282,255,13,'paper','ink',6);rect(c,932,224,140,92,'paleRed','red',4);laserAt(c,951,240,12);rect(c,925,320,115,69,'glass','wet',4);text(c,852,403,310,'L2 / 右后部斜射',25,'red',true);arrow(c,[[972,356],[720,447]],'red',3,true);
 rect(c,744,555,172,103,'paleAmber','amber',5);laserAt(c,783,571,0);text(c,735,674,350,'L3 可选 / 近竖直向下',23,'amber',true);circle(c,829,610,20,'paper','red');
 text(c,220,555,430,'窗片从下方装入压框；\n压框螺丝朝干区，盖板打开后能操作。',23,'wet');
 dim(c,115,815,1215,815,'顶板覆盖四块侧板；分件拼接，不要求整板一次打印');
 // laser port section
 text(c,60,890,1150,'B—B 局部剖面 / 斜槽只定位，铰接支架负责细调',29,'ink',true);
 rect(c,180,975,730,170,'bg','ink',6);rect(c,180,1136,240,12,'ink','ink');rect(c,625,1136,285,12,'ink','ink');rect(c,397,1146,250,12,'glass','wet');
 path(c,[[305,1090],[460,1015],[485,1065],[330,1140]],'ink',3,true,'paleTeal');laserAt(c,407,1031,-22);circle(c,354,1080,14,'paper','ink');
 arrow(c,[[478,1090],[525,1151],[620,1280]],'red',4);path(c,[[390,1164],[660,1164]],'wet',3);text(c,175,1190,270,'雾区',22,'wet',true);text(c,180,938,480,'干区：PCB、接头、调角度螺丝',23,'dry');
 arrow(c,[[671,1210],[650,1164]],'wet',2);text(c,685,1195,490,'透明光学小窗＋压框＋密封面\n尺寸按最大调角范围确定',22,'wet');
 note(c,1310,85,705,'一个小舱，三种调整','① 滑轨：左右／前后位置\n② 底座转向：朝向哪一块镜片\n③ 俯仰铰链：向下照的角度','red');
 note(c,1310,325,705,'PCB托盘不能挡住三针排针','接头出口、线弯曲及锁紧工具空间都预留。\n板尺寸未确认，托盘做成可单独重打的小件。','dry');
 note(c,1310,535,705,'透明小窗是新增的材料需求','优先用MakerSpace透明亚克力余料。\n乳白扩散板不能替代；开口也不能当作隔雾窗。\n拿不到余料时，改为从现有透明侧板入射。','amber');
 note(c,1310,790,705,'第三个竖直射位：先留空白盖','应偏离舵机和转轴中心，避免被机构挡光。\n必须有合适倾角的镜片承接，不默认能命中。','amber');
 note(c,1310,1015,705,'湿气管理与光路验证分开处理','窗片隔雾不等于激光防护。镜片运动后反射方向\n也变，需检查全摆角光路及合适的光束终止位置。','red');
}

{
 const {b,c}=board('22 舵机传动与镜片夹持 / 装配细节',0,1760,'03 / 转轴不会掉，镜片不会慢慢滑下来','顶部驱动、底部承重；采用原装舵盘，不打印微小花键。示意放大，零件间距为解释而展开。');boards.push(b);
 text(c,65,10,1050,'C / 舵机—舵盘—连接件—转轴',30,'ink',true);
 // servo inverted with ears
 rect(c,350,100,235,200,'dry','dry',6);rect(c,290,269,355,22,'ink','ink');rect(c,270,291,90,25,'bg','ink');rect(c,575,291,90,25,'bg','ink');circle(c,309,282,13);circle(c,625,282,13);rect(c,443,300,50,53,'amber','amber');
 text(c,65,120,245,'MG90S 倒装\n输出轴朝下',26,'dry',true);arrow(c,[[300,166],[350,166]],'dry');
 text(c,700,140,455,'两个安装耳支撑在打印台阶上；\n用原装小螺丝或独立压条固定。\nM3不能硬塞进小耳孔。',23,'muted');arrow(c,[[702,265],[645,282]],'ink',2);
 rect(c,346,400,240,20,'bg','ink',5);circle(c,468,410,19,'paper','ink');path(c,[[468,368],[468,443]],'ink',3);text(c,65,385,245,'原装舵盘\n中心螺丝锁回舵机',24,'ink',true);arrow(c,[[309,413],[346,413]],'ink',2);
 rect(c,370,485,200,95,'paleTeal','dry',6);rect(c,405,580,130,55,'bg','ink',3);text(c,700,457,480,'打印连接件包住舵盘并机械固定。\n先装舵盘中心螺丝，再装连接件；\n检修时从顶部打开，保留工具入口。',23,'muted');arrow(c,[[700,565],[570,535]],'dry',2);
 rect(c,445,650,50,325,'ink','ink',4);rect(c,420,650,100,47,'paleTeal','dry',4);text(c,65,653,285,'上下滑配接头\n只传扭矩，不吊重量',24,'dry',true);arrow(c,[[340,690],[420,678]],'dry',2);text(c,700,678,480,'轴向浮动先按约1 mm设计预留；\n横向有键形定位，不能自由打滑。\n顶盖高度与轴长最后配合调整。',23,'muted');
 // bottom journal thrust seat
 rect(c,380,1005,180,70,'bg','ink',5);rect(c,445,975,50,38,'dry','dry');rect(c,328,1075,295,16,'paper','ink');rect(c,315,1110,320,35,'ink','ink');path(c,[[365,1091],[365,1110]],'ink',4);path(c,[[580,1091],[580,1110]],'ink',4);arrow(c,[[470,914],[470,1005]],'dry',5);text(c,60,1018,250,'底部轴座\n托住轴与镜片',24,'dry',true);text(c,700,1005,480,'承重肩落在轴座；导向孔限制侧向晃动。\n轴座下设支撑梁，不让薄底板单独受力。\n打印摩擦与同轴度需要先做小样测试。',23,'muted');
 dim(c,350,65,585,65,'机身约22.8×12.2×28.5');
 // mirror back support detail
 text(c,1260,10,760,'D / 镜片背面托架与两半式夹环',30,'ink',true);
 rect(c,1280,140,400,400,'glass','ink',3);rect(c,1300,506,360,32,'ink','ink',3);rect(c,1395,260,170,200,'bg','ink',5);rect(c,1565,330,185,55,'ink','ink',3);rect(c,1765,170,43,520,'ink','ink',4);
 path(c,[[1750,307],[1815,307],[1845,327],[1845,391],[1815,411],[1750,411],[1730,389],[1730,329]],'dry',3,true,'paleTeal');path(c,[[1786,307],[1786,411]],'dry',2);circle(c,1827,327,12);circle(c,1827,390,12);
 rect(c,1750,415,75,120,'bg','ink',3);rect(c,1750,540,75,60,'paleTeal','dry',3);
 note(c,1250,735,770,'镜片：50.8方，厚约1.02（商品标称）','背托支撑薄镜片，底部托边承接重量。背胶先用\n镜片自带胶层测试；不在镜面正面打孔。','ink');
 note(c,1250,945,770,'夹环夹紧＋间隔套定位','夹环两半用螺丝合拢；下面的间隔套／台阶阻止\n向下滑。镜片角度在托架中定义，避免挤弯镜片。','dry');
 note(c,1250,1150,770,'三块镜片的全运动空间都要检查','检查镜片之间、侧板、顶盖和夹臂是否碰撞。\n小角度往复起步；收到实物后确认舵盘及镜片厚度。','amber');
 text(c,1295,560,410,'背面视图 / 镜面朝纸面后方',21,'muted');text(c,1855,325,175,'夹环螺丝',21,'dry');text(c,1855,453,175,'间隔套',21,'ink');
}

{
 const {b,c}=board('23 底座俯视与布线 / 干湿分离',2260,1760,'04 / 底座内部：安装、接线、送雾和检修','低压适配器放盒外。ESP32由USB供电；灯板、舵机使用独立5V支路，共地。雾化头使用原装24V电源。');boards.push(b);
 text(c,55,5,1110,'E / 底座俯视，拿掉乳白底板',29,'ink',true);
 rect(c,105,135,1115,680,'bg','ink',8);text(c,110,78,500,'后侧 / 接口与检修方向',23,'muted');
 rect(c,1170,110,36,140,'paleTeal','dry',3);arrow(c,[[1188,110],[1188,160],[370,160],[370,335]],'dry',4);
 rect(c,140,220,300,540,'paleTeal','dry',6);text(c,165,240,250,'干区',28,'dry',true);rect(c,171,330,221,110,'paper','dry',3);text(c,185,350,200,'ESP32＋接线托盘',23,'dry',true);rect(c,180,510,190,100,'paper','dry',3);text(c,192,532,170,'5V供电分支\nAHCT125＋电容',20,'dry');text(c,160,665,265,'USB接头朝后\n留插拔与弯线空间',22,'dry');
 rect(c,472,270,385,385,'paper','line',5);rect(c,518,316,292,292,'paleRed','red',4);text(c,548,424,240,'LED 80×80\n托盘可调高度',28,'red',true);arrow(c,[[370,555],[490,555],[518,555]],'red',4);arrow(c,[[392,395],[475,395],[518,395]],'dry',3);
 rect(c,900,220,278,540,'glass','wet',6);text(c,920,238,240,'湿区 / 独立水盒',25,'wet',true);rect(c,926,354,225,290,'glass','wet',8);circle(c,1038,510,155,'bg','ink');text(c,952,487,175,'雾化头 Ø46',23,'ink',true);text(c,925,295,235,'机身高度／水深待确认',19,'amber');
 arrow(c,[[1095,367],[1095,265],[1095,206]],'wet',4);text(c,917,160,250,'短而宽的出雾接口',21,'wet');arrow(c,[[1126,627],[1160,627],[1160,790]],'wet',3);text(c,905,680,250,'原装线独立出口\n水盒向后抽出／加水',21,'wet');
 dim(c,105,860,1220,860,'底座外廓约320×220起步；后侧线槽需另计外伸');
 // led stack section
 text(c,55,940,1110,'F / 灯板与扩散板局部剖面',29,'ink',true);
 rect(c,195,1040,780,14,'glass','wet');rect(c,195,1054,780,10,'paper','ink');text(c,210,1000,760,'上方：雾区 / 周边接水与密封，不能让水落入灯腔',21,'wet');
 rect(c,320,1220,470,12,'red','red');rect(c,305,1235,500,20,'bg','ink');rect(c,290,1255,30,70,'ink','ink');rect(c,790,1255,30,70,'ink','ink');path(c,[[320,1190],[320,1300]],'line',2,false,null,true);path(c,[[790,1190],[790,1300]],'line',2,false,null,true);
 arrow(c,[[390,1204],[325,1076]],'red',2,true);arrow(c,[[720,1204],[825,1076]],'red',2,true);dim(c,1000,1070,1000,1220,'30 / 40 / 50\n三档先测试');text(c,190,1330,970,'目标：中央柔和面光，向外围渐暗；单块8×8不保证整底面均匀。',22,'red');
 note(c,1310,65,710,'顶部线束：可拆，不穿转轴','舵机三芯＋最多三组激光预留线束。\n后侧槽净空先按14×10设计，接头从侧面装入，\n盖板不夹线；顶盖内留检修余线。','dry');
 note(c,1310,290,710,'底座内接到哪里','舵机红线→独立5V；棕／黑→公共GND；\n橙／黄→GPIO33控制支路（沿用缓冲芯片）。\nLED数据→GPIO27控制支路；灯板电源独立。','dry');
 note(c,1310,545,710,'激光三针：先留位置，不猜针序','已购页缺少可靠针脚电路图。三针不一定全部使用；\n先核对丝印和实物电路，再决定供电／控制接法。\n不把5V激光模块直接接到ESP32 GPIO供电。','red');
 note(c,1310,800,710,'已确认：雾化头直径46，原装24V电源','未确认：高度、要求水深、侧出线占位。\n因此水盒座可更换，不能先把水盒与大底座\n做成不可拆的一体件。','wet');
 rect(c,1295,1060,755,265,'paleAmber',null,8);text(c,1320,1080,705,'首轮打印与装配验证',28,'amber',true);text(c,1320,1135,705,'先打板槽小样、舵机座、激光调角支架、轴座。\nM3通孔先试3.4；8轴导向孔先试8.4与8.6。\n3mm名义板厚不是精确厚度，板槽需实测。\n完整外壳后打，避免一个小孔导致大件重印。',23,'amber');
}
await $fig.done();
return {root:{id:master.node.id,name:master.node.name,width:master.node.width,height:master.node.height},boards:boards.map(b=>({id:b.node.id,name:b.node.name,width:b.node.width,height:b.node.height})),laserSymbol:laser.node.id};
