from pathlib import Path
import json,html
rows=json.loads(Path('work/bom-v3.json').read_text())
E=html.escape
parts=''
for r in rows:
    k,name,asin,price,qty,note,group=r
    parts+=f'<tr data-kind="{group}" data-cost="{price*qty:.2f}"><td><input class="buy" type="checkbox" checked aria-label="计入{k}"></td><td>{k}</td><td><a href="https://www.amazon.com/dp/{asin}" target="_blank" rel="noopener">{E(name)}</a><small>{asin}</small></td><td>{qty}包</td><td>${price:.2f}</td><td>${price*qty:.2f}</td><td>{E(note)}</td></tr>'
models=[
('M1 镜片夹＋开口抱箍','同款3套','5mm轴孔采用开口夹紧，内置M3螺母槽。镜片用实测50.8×50.8×约1mm做边框，背面托平，四边/角部有限位唇。先试1片再打印另2片。','把抱箍沿轴滑到所需高度，转到0°/120°/240°后锁紧。镜片不打孔，不只靠背胶。'),
('M2 顶部双轴承座＋限位环','轴承座1，限位环2','625ZZ尺寸5×16×5mm，两颗上下间隔约35–45mm；外圈由座体定位和盖片保留。上限位环经小垫圈接触上轴承内圈承托，不能摩擦外圈。','打印前做16mm轴承窝试片；不强行敲击轴承。先检查轴转动自由、轴向不掉落。下限位环防上窜，不能夹死轴承。'),
('M3 MG90S安装座＋轴上摇臂','各1件','用已有原装舵盘，不打印花键。两轴中心距约60mm；金属轴摇臂半径匹配原舵盘可用孔，通常约8–10mm。安装座留调节槽。','原舵盘和打印摇臂之间用约1mm金属丝弯Z形连杆，可复用大曲别针。两摇臂中位垂直于两轴连线，避开死点。先±10°试转，再考虑±20°。'),
('M4 外框、上下盖及底座','1套，长角柱分段','竖板152.4×304.8×3mm，四片围成窄长方柱；槽宽先做3.1/3.2/3.3mm试片。外罩总宽约165–175mm，接露盘净宽必须容纳它。建议底座约220×220×90mm，顶舱约75mm。','框架承担顶舱与转子的重量；板材只做罩。304.8mm长角柱可分2段打印，用搭接接头＋M3螺丝。打印机平台能否放220mm底座需先确认，否则分体。'),
('M5 灯板托架＋扩散框＋电路托座','各1件，可合并','灯板实际边长约80mm，四边轻压固定不钻灯板；发光面到描图纸先留25–35mm。ESP32与小信号面包板用绝缘卡座，USB口朝外。','这些结构固定在可拆底板上；电源线由连接器直接分支，面包板只走信号和芯片小电流。'),
('M6 激光夹具、管口卡扣','各1件，暂后做','激光夹孔按实物直径设计，预留角度调节与独立挡光位置。管口按成品软管实测外径建模，位置高于接露盘挡水边。','激光镜片运动全程光路未定版，不能凭示意图确定夹具角度。软管不要穿过下方电路舱。')]
modelrows=''.join('<tr>'+''.join(f'<td>{E(x)}</td>' for x in r)+'</tr>' for r in models)
days=[('1','清点与实测','逐个点亮LED、检查MG90S中位及可用行程、雾化器独立运行。测板、镜、轴、盘、舵盘孔。先用手转镜片＋小灯观察反射，确认值得继续。'),('2','接口建模与试片','先打印镜片卡槽、5mm轴孔、16mm轴承窝和3mm板槽试片。校正配合后再出完整支架；不一口气打印整套。'),('3','打印与装空轴','打印框架与顶舱；装双轴承、限位环、空轴、MG90S和连杆。先±10°无负载运行，确认不卡住、不掉轴。'),('4','装镜片与外框','装三片镜框，中心距展示舱顶约70/145/220mm；总扫掠直径≤120mm。轻锁夹具并手动检查间隙，通电运行至少30分钟观察抖动与升温。'),('5','LED与真实API','先完成LED渐变，再加入Open-Meteo云量值。断网保留最后有效数据；开机显示中性弱光。所有电源支线固定，插头有应力释放。'),('6','单独试雾，再整合','先不装电路、只装接露盘与外罩试雾，查冷凝水。确认托盘/周边无漏后装回干区电路，小雾运行观察。纸扩散片不得受潮。激光仅在受控条件下另测。'),('7','稳定性与作品集记录','在有人看护的条件下按预计展览时长测试，记录噪声、抖动、温度、湿度与漏水。拍白天结构照和暗场视频；在作品集中区分实测效果与概念效果。')]
dayrows=''.join(f'<tr><td>第{d}天</td><td>{E(a)}</td><td>{E(b)}</td></tr>' for d,a,b in days)
s='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>镜面光雾装置｜低成本完整计划 V3</title><style>
:root{--ink:#172b3a;--blue:#17699b;--line:#d7e1e8;--pale:#f1f6fa;--warn:#995118}*{box-sizing:border-box}body{margin:0;background:#edf1f4;color:var(--ink);font:16px/1.75 -apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans CJK SC",sans-serif}main{max-width:1260px;margin:auto;padding:50px 40px 90px;background:white}header{border-top:8px solid var(--blue);padding-top:26px}h1{font-size:38px;line-height:1.3;margin:12px 0}h2{font-size:26px;margin:48px 0 18px;border-bottom:1px solid var(--line);padding-bottom:12px}h3{font-size:19px;margin-top:26px}p{margin:12px 0}.meta,small{color:#5f7280}small{display:block;font-size:12px}.tag{color:var(--blue);letter-spacing:2px;font-weight:700}.note{background:var(--pale);padding:18px 22px;border-left:4px solid var(--blue);margin:20px 0}.warning{background:#fff7ee;border-color:#b77939}a{color:#12618f;text-decoration:none}a:hover{text-decoration:underline}img{width:100%;height:auto;border:1px solid var(--line)}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.65}th,td{border-bottom:1px solid var(--line);text-align:left;padding:12px 10px;vertical-align:top}th{background:var(--pale);font-weight:650}td:nth-child(2){white-space:nowrap}td a{font-weight:600}.scroll{overflow:auto}#bom{min-width:1100px}#bom td:last-child{min-width:360px}#bom td:nth-child(3){min-width:200px}#bom td:nth-child(4),#bom td:nth-child(5),#bom td:nth-child(6){white-space:nowrap}.budget{display:flex;gap:18px;flex-wrap:wrap}.budget>div{padding:18px;background:var(--pale);flex:1;min-width:220px}.budget b{display:block;font-size:31px;color:var(--blue)}button{padding:10px 15px;border:1px solid var(--line);background:white;border-radius:5px;color:var(--blue);font-size:14px;cursor:pointer}.buttons{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:18px 0}pre{white-space:pre-wrap;background:#172b3a;color:#e8f0f5;padding:22px;line-height:1.8;border-radius:4px}.subtle{font-size:14px;color:#617582}ul,ol{padding-left:24px}li{margin:8px 0}input{accent-color:var(--blue)}.status{font-weight:700;color:var(--blue)}@media(max-width:700px){main{padding:25px 16px}h1{font-size:28px}table{font-size:13px}}@media print{body{background:white}main{max-width:none;padding:10px}.buttons{display:none}table{font-size:10px}#bom{min-width:0}#bom td:last-child{min-width:0}.scroll{overflow:visible}h2{break-after:avoid}tr,img,.note{break-inside:avoid}a{color:inherit}}
</style><main><header><div class="tag">TDF / AMBIENT DISPLAY / V3</div><h1>旋转镜面光雾装置<br>低成本采购、建模与一周装配计划</h1><p class="meta">美亚商品页面与搜索结果核价：2026-11-22 · USD · 未含税与运费 · 已有ESP32、MG90S不重复购买</p></header>
<div class="note"><b>本版采购依据：</b>复用普通MG90S做缓慢往返摆转，替代前面步进电机/360°连续转动的方案。外罩缩为四片6×12英寸板围合的窄长柱；底光用8×8灯板和干区描图纸扩散。雾化成品整机放外面。此文件是实施计划与接口草案，尚未生成最终STL或验证光路。</div>
<h2>1 / 最终要做出的行为</h2><p>三片相同的方镜安装在同一根竖轴的不同高度和转角上，整体缓慢摆转。底部弱白LED光经过扩散托出雾的体积，镜片改变反光位置。灯光用真实云量数据缓慢改变亮区面积和亮度；机械运动先独立慢速循环。激光保留一束单色光的方向，但不是靠购买模块就保证形成多层光网。</p><p><b>一周内的基本完成标准：</b>能稳定完成“实体运动＋API驱动LED＋可控雾量”，没有露出的杂乱接线，干区无凝露。公开展示激光还需单独完成光路和挡光验证，不能把这个条件当作已经解决。</p>
<img src="结构图04-MG90S省钱版.png" alt="MG90S省钱版结构图"><p class="subtle">图为结构关系示意，局部不按统一比例；所有配合孔与盘内净尺寸须实测后确定。此前300mm宽、步进电机的图不作为本版加工尺寸。</p>
<h2>2 / 预算先说清楚</h2><div class="budget"><div>主方案，不含激光实验包<b>$161.96</b>所有材料整包买新</div><div>加$5.99激光实验包<b>$167.95</b>仍不等于展览激光已定版</div><div>借齐小耗材，并复用接露盘<b>$101.65</b>含激光实验包；仅在确实借到时成立</div></div>
<p>另外预留约$3–10打印耗材，这是估算，取决于学校收费和实际重量。若焊台、万用表、打印机等工具需自行购买，工具费另计。没有把整包轴承、螺丝和线材偷换成“只用一个”的单价。</p>
<p><b>最值得省钱的做法：</b>先去课程耗材柜找M3螺丝、330Ω、0.1µF、1000µF、导线、面包板、拨杆端子和保险丝座，再按缺项下单。不要为了一个电阻重复买一整包。缓冲芯片若借不到，仍需采购。</p>
<h2>3 / 完整Amazon采购清单</h2><p>“包数”是实际要买的数量。每行链接都指向对应商品。价格可能变化；卖家、尺寸、选项和送达日要以你下单时为准。只有L1是激光实验选项；其余项目若能借到对应材料即可取消。</p><div class="buttons"><button id="all">全选</button><button id="borrow">借到小耗材与接露盘后</button><button id="nolaser">暂不买激光</button><span>当前勾选小计：<b id="total" class="status"></b></span></div><div class="scroll"><table id="bom"><thead><tr><th>计入</th><th>编号</th><th>商品 / 链接</th><th>包数</th><th>每包</th><th>小计</th><th>买哪个、用多少、怎样放</th></tr></thead><tbody>''' + parts + '''</tbody></table></div>
<p class="subtle">核价依据：部分为商品详情页，部分为Amazon搜索卡片；未进行结账核价或购买。未声称全站绝对最低价，所选是本次找到的低价且规格可对应的候选。工具、曲别针、少量胶带/热缩管及打印耗材不在上表Amazon小计中。</p>
<h3>雾化器：便宜头和成品整机，二选一</h3><p><a href="https://www.amazon.com/dp/B0GJ3QZ5N4">ZORZA 5V USB雾化头 $9.59</a> 是低价实验替代。它不是带管送雾整机，实际雾量与USB电流未验证。若把它装进独立小水杯，放在展示舱底部的湿区内，可不做远程送雾，但会看见水杯，并需要独立USB电源和水位安装；绝不能把水杯放进电路底座。若仍要放盒外并用管输送，还需水箱、低速送风及管路，不能只按$9.59计算。<b>为了隐藏水杯、减少一周内的调试工作，上表选$29.89带管成品；不同时买两种。</b></p>
<h3>激光：便宜不代表同一规格</h3><p><a href="https://www.amazon.com/dp/B0786BLLXD">KY-008 $5.99/3个</a> 是卖家标称5mW的测试品；<a href="https://www.amazon.com/dp/B00ZR80S9S">Quarton VLM-650-03 LPT $15.99/个</a> 的商品页明确标注Class 2、低于1mW。后一项替换L1会使表中材料总价增加$10。红色低功率光在雾中的线条可能较弱，需要实测；不通过升级大功率去追效果图。</p><p>旋转镜面可能把激光扫向观察者，镜面反射不会因为加了雾就消失。透明/磨砂亚克力不充当激光防护罩。先用普通小灯检查镜面与结构；激光若要加入公开展示，必须把全运动范围的出射光限制在适当的挡光终止区域，并请课程技术人员一起核验。多个廉价镜片也不会自动产生稳定可控的多次反射。</p>
<h3>外罩的替代买法，二选一</h3><p>上表四片真亚克力合计$13.98，省商品费但需要打印外框。<a href="https://www.amazon.com/dp/B0D1GDXM8L">MECCANIXITY 8×8×12英寸成品透明罩，搜索卡片$28.89</a> 可作为少做外框的替代，但尺寸不同，需要重排托盘、顶舱和底座，不能直接套用当前图。<a href="https://www.amazon.com/dp/B0CZ6M1N4M">Egofine 8×12英寸六片装$7.64</a> 更便宜，详情写PET、约1mm，并非3mm真亚克力；本版不把它偷换成相同材料。</p>
<h2>4 / 哪些需要建模</h2><p><b>金属轴、轴承、镜片、舵盘、水箱、电路都不需要建模制造。</b>建模的是它们之间的连接件，以及采用散装板材时所需的外框/底座。镜框与轴夹可以合为同一种零件，重复打印3套。</p><div class="scroll"><table><thead><tr><th>模型</th><th>数量</th><th>设计起点</th><th>安装要点</th></tr></thead><tbody>''' + modelrows + '''</tbody></table></div>
<p>建议黑色PETG打印机械件和外框；先用现有耗材试片也可以。预计打印用量约150–300g只是初步预算，最终以切片结果为准。FDM打印件不能直接当作已防水的水槽，本版接露盘使用现成连续底容器。</p>
<h2>5 / 装配，按真实顺序</h2><ol><li><b>先装顶部传动小总成。</b>轴承压入/夹入座，穿金属轴，装限位环和摇臂。上限位环承托在轴承内圈，检查转轴不下坠；MG90S通过连杆推动摇臂，舵机不承受转子重量。</li><li><b>再装镜片。</b>把镜片放进边框，边框背托平整。三套抱箍滑到不同高度，旋转错位再锁紧。先手动摆动检查不碰壁，再空载/轻载通电。</li><li><b>装底座干区。</b>底板上先固定LED托架、ESP32卡座、小信号面包板和分线连接器。灯朝上，线沿边走。底板螺丝可拆；USB插口朝外。</li><li><b>装扩散与接露盘。</b>灯上方约25–35mm安装描图纸框，描图纸留在干区；其上是连续透明盘底。盘在周边承托条上落稳，转轴不穿盘底。四面板下沿落在接露盘的接水范围内，确认侧壁凝露也落进盘里。</li><li><b>装罩和送雾管。</b>四片透明板被角柱夹紧。顶部有排气/观察余量，不做密闭压力容器。雾从展示舱低侧进入，管口高于盘挡水边；软管避免U形积水并按成品设备要求回坡。</li><li><b>最后合并。</b>雾化器和适配器都留盒外。不带电先试水雾与凝露，再装回干区电路进行有人看护的运行测试。发现电路舱受潮即停机、排查，不能靠热胶掩盖漏水。</li></ol>
<h2>6 / 电气连接与API计划</h2><pre>外置5V 5A → 3A保险丝 → 正极分线连接器
                          ├→ LED板5V
                          ├→ MG90S正极
                          └→ SN74AHCT125的5V
电源负极 → 负极分线连接器 → LED GND / 舵机GND / 缓冲器GND / ESP32 GND

ESP32 USB供电：只把GND与上述系统相连，不再把外部5V并到开发板5V脚。
ESP32 GPIO_DATA → AHCT125 → 330Ω → LED DIN
ESP32 GPIO_SERVO → AHCT125另一通道 → MG90S信号线
LED入口并联1000µF，正极接5V、负极接GND；芯片电源脚旁放0.1µF。
成品雾化器 → 原装适配器独立供电，无需接ESP32。
激光预留独立开关和供电；不从GPIO直接驱动或给模块供电。</pre>
<p>标准DIP-14 AHCT125的第一通道：14脚接5V，7脚接GND，1脚/OE接低使能，2脚A输入，3脚Y输出。第二通道4脚/OE、5脚A、6脚Y。未使用通道的输入固定电平、输出悬空，/OE置高禁用；实际接线以芯片数据手册为准。ESP32具体型号尚未确认，所以不提前锁死GPIO编号。LED板大电流与舵机电流不通过面包板。</p>
<p><b>API：</b>使用<a href="https://open-meteo.com/en/docs">Open-Meteo</a>的current cloud_cover天气模型值，每10分钟请求；30–60秒平滑过渡。云量少→较大的弱亮区；云量多→较小、更暗的亮区。亮区数量先在8–64之间变化，LED软件电流上限先设约1A并实测。断网保留最后有效值。舵机运动先不受API频繁扰动，使用平滑往返；雾独立手动调低。</p>
<p>普通位置型MG90S先测试中位与小角度行程，不把型号当作360°连续旋转保证。先从±10°、约10–20秒一趟调起，观察齿感和抖动再定。低速微型舵机不保证展览级无声与丝滑；若达不到预期，在第1天就发现并缩短行程，不在最后一天才更换整个传动。</p>
<h2>7 / 一周进度</h2><p>以下7天从关键零件齐套开始计算，Amazon送达日期尚未按你的地址逐项验证；物流不包含在装配时间里。</p><table><thead><tr><th>日期</th><th>任务</th><th>当天完成条件</th></tr></thead><tbody>''' + dayrows + '''</tbody></table>
<h2>8 / 不买什么；还需借什么</h2><p><b>本版不另买：</b>ESP32、MG90S、PCA9685、步进电机、ULN2003、RGB激光、额外送雾风扇/软管/水箱（成品方案已含）、电池与充电板、精密光学镜、镜片切割工具、热熔铜螺母。</p><p><b>借用工具：</b>3D打印机、卡尺、万用表、烙铁与焊锡、剥线钳、尖嘴钳、螺丝刀/内六角。需要确认你手上的ESP32数据线与原装MG90S舵盘/中心螺丝都在。</p><p><b>少量辅料：</b>曲别针或约1mm铁丝用于连杆，绝缘胶带/热缩管保护裸露焊点，少量线夹/扎带作应力固定。优先复用课堂耗材；若缺少，可用<a href="https://www.amazon.com/s?k=jumbo+paper+clips">曲别针检索</a>、<a href="https://www.amazon.com/s?k=heat+shrink+tubing+assortment">热缩管检索</a>、<a href="https://www.amazon.com/s?k=mini+cable+ties">扎带检索</a>寻找小包装。这3个是检索入口，未作为已核价SKU计入预算，预留约$0–5。</p>
<h2>9 / 技术资料与待验证项</h2><p>供电与信号依据：<a href="https://learn.adafruit.com/adafruit-neopixel-uberguide/best-practices">Adafruit NeoPixel Best Practices</a>、<a href="https://www.ti.com/product/SN74AHCT125">TI AHCT125数据手册</a>、<a href="https://towerpro.com.tw/product/mg90s-3/">TowerPro MG90S规格</a>、<a href="https://www.elegoo.com/blogs/arduino-projects/elegoo-electronic-fun-kit-upgraded-electronic-fun-kit-tutorial">ELEGOO耗材包官方资料</a>、<a href="https://open-meteo.com/en/docs">Open-Meteo API文档</a>。</p><p><b>尚未验证：</b>具体ESP32板型、你已有MG90S的真实行程和抖动、转轴与轴承公差、接露盘内净尺寸及水密性、长期凝露、实际雾量和视觉反差、激光实测功率及全运动光路。方案不保证复现概念渲染的亮度、雾密度或多束光效果。购买模块不等于这些条件已解决。</p><p class="meta">V3 / 本文件为可核对的采购与装配计划；未替用户下单，未声称机械或光学样机已经制造测试。</p>
</main><script>const rs=[...document.querySelectorAll('#bom tbody tr')];function calc(){document.querySelector('#total').textContent='$'+rs.reduce((s,r)=>s+(r.querySelector('input').checked?+r.dataset.cost:0),0).toFixed(2)}document.querySelectorAll('.buy').forEach(c=>c.addEventListener('change',calc));document.querySelector('#all').onclick=()=>{rs.forEach(r=>r.querySelector('input').checked=true);calc()};document.querySelector('#borrow').onclick=()=>{rs.forEach(r=>r.querySelector('input').checked=!(r.dataset.kind==='小耗材'||r.children[1].textContent==='A15'));calc()};document.querySelector('#nolaser').onclick=()=>{rs.filter(r=>r.dataset.kind==='激光实验').forEach(r=>r.querySelector('input').checked=false);calc()};calc();</script></html>'''
Path('outputs/镜面光雾装置-V3低成本完整计划.html').write_text(s)
# user-facing shopping list as plain text and TSV; no extra skill for plain-text list
lines=['镜面光雾装置 V3｜Amazon采购清单','核价日：2026-11-22；USD，未含税/运费。已有ESP32与MG90S不再买。','不含激光：$161.96；含低价激光测试包：$167.95；打印与工具另计。','']
for r in rows:
 k,name,asin,price,qty,note,group=r
 lines.extend([f'{k} {name} | 买{qty}包 × ${price:.2f} = ${price*qty:.2f}',f'https://www.amazon.com/dp/{asin}',note,''])
lines.extend(['替代：USB雾化头$9.59（未含水箱、USB电源和送雾附件）：https://www.amazon.com/dp/B0GJ3QZ5N4','替代：Class 2红光模块$15.99：https://www.amazon.com/dp/B00ZR80S9S','完整安装、建模、API及一周计划见同目录HTML。'])
Path('outputs/Amazon采购清单-V3.txt').write_text('\n'.join(lines))
print('Wrote complete plan',len(s),'characters; BOM rows:',len(rows))
