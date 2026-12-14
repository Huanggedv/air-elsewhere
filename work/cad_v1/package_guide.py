from pathlib import Path
import json, re, html, zipfile, hashlib
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs'/'光雾装置_首批试打_V1'
r=json.loads((OUT/'尺寸与网格检查.json').read_text())
proof={'software':'BambuStudio 02.09.01.70, local CLI','test_printer':'A1 mini 0.4 nozzle (verification reference, NOT the user confirmed printer)',
       'settings':{'layer_height_mm':.2,'wall_loops':4,'sparse_infill':'25% grid','material':'PLA Basic','scale':'100%','first_two_plates_support':False,'laser_plate_support':True},'plates':[]}
for i in ['01','02','03']:
    t=(ROOT/f'work/cad_v1/slice_plate_{i}.log').read_text()
    hit=re.search(r'return_code=0, error_message=Success\., slice_time_s=([\d.]+), pring_time_s=([\d.]+), filament_usage_g=([\d.]+)',t)
    assert hit,(i,'no positive slice success evidence')
    proof['plates'].append({'plate':i,'success':True,'estimated_print_minutes':round(float(hit[2])/60,1),'filament_g':round(float(hit[3]),2)})
proof['note']='Core 3MF geometry opens in Bambu Studio. Delivered files contain no G-code or locked printer preset. Re-slice for the actual printer and filament. Physical print, fit, load and laser-path tests remain to be done.'
(OUT/'Bambu切片验证.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
rows=[]
for code,d in sorted(r['parts'].items()):
    dims=' × '.join(f'{q:g}' for q in d['print_bbox_mm'])
    rows.append(f'<tr><td><a href="STL/{code}.stl">{html.escape(code)}.stl</a><br><b>{html.escape(d["description"])}</b></td><td>{dims}</td><td>{d["quantity_for_one_test_set"]}</td><td>{html.escape(d["notes"])}</td></tr>')
css='''*{box-sizing:border-box}body{margin:0;background:#edf1f3;color:#253b48;font:16px/1.8 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif}main{max-width:1180px;margin:auto;background:white;padding:40px 48px 90px}h1{font-size:34px;line-height:1.3}h2{font-size:24px;margin-top:44px;padding-bottom:9px;border-bottom:1px solid #dbe3e8}h3{font-size:19px}a{color:#146a7a}table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #d8e2e7;padding:11px}th{background:#eff4f6}.note{background:#eaf5f5;border-left:4px solid #217b82;padding:17px 22px;margin:20px 0}.trial{background:#fff4e4;border-color:#b07b36}img{width:100%;height:auto;display:block;margin:22px 0}.small{font-size:13px;color:#677f8b}code{background:#f0f4f6;padding:2px 5px}li{margin:8px 0}.scroll{overflow-x:auto}.cta{display:inline-block;margin:6px 12px 6px 0;padding:12px 18px;background:#235565;color:white;border-radius:4px;text-decoration:none}@media(max-width:700px){main{padding:25px 18px}h1{font-size:28px}}@media print{body{background:white}main{max-width:none;padding:5px}table{font-size:10px}h2{break-after:avoid}tr,img,.note{break-inside:avoid}}'''
s=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>光雾装置 · 首批试打 V1</title><style>{css}</style><main>
<p class="small">2026-11-23 / 全部按毫米建模 / 尺寸试配版 V1</p><h1>先试小件，再打印完整城市顶盖</h1>
<div class="note"><b>现在可以直接导入 Bambu Studio 的是这11种STL、3盘3MF几何文件。</b>第一盘包含2个尺寸量规、1个舵机座、2根压条；第二盘验证一片镜面的手动转轴；第三盘激光槽可选。3MF按毫米写入，STL数值按毫米解释，保持100%比例。3MF不带打印机预设，导入后选择你实际的机器、喷嘴、材料，再切片。</div>
<a class="cta" href="3MF/01_START_fit_and_servo.3mf">先打开第一盘</a><a class="cta" href="3MF/02_SINGLE_MIRROR_manual_rotor.3mf">第二盘：一片镜面试转</a><a href="3MF/03_OPTIONAL_laser_trial.3mf">可选激光槽</a>
<h2>1 / 哪些尺寸有依据，哪些需要试配</h2>
<p>MG90S以<a href="https://towerpro.com.tw/product/mg90s-3/">TowerPro厂家页面</a>的22.8mm机身长度、12.2/12.4mm宽度、32.5mm安装耳总跨度为参考。厂家同页宽度数据有差异，所以主体开口做成24.0×13.2mm；两端用宽支承面托住耳朵，使用跨耳压条，<b>不猜耳朵小孔的孔距</b>。这是有余量的试装座，不代表所有MG90S克隆版本已经实测适配。</p>
<p>镜片按你订单中2英寸方镜的标称50.8mm做托盘，导边内宽51.6mm，总余量0.8mm；镜片实际边长和厚度仍待到货核对。方轴由我们自己打印，截面8×8mm、四条长边有0.3mm小倒角；插座方孔8.4mm。底端改用Ø8mm圆轴颈＋Ø8.5mm塑料导向座，便于低速试转。</p>
<div class="note trial"><b>本批没有把未确认尺寸的大件锁死。</b>完整城市顶盖、大外壳、水盒、LED托盘、最终长轴、原装舵盘连接件都留待小样/实物确认后建模。90mm轴只用来装一片镜面手动试转，不是整仓最终轴长；镜面托盘是竖直试装姿态，最终倾角、三镜间距及运动范围仍需整机校核。</div>
<h2>2 / 打印顺序和参考设置</h2>
<table><tr><th>盘</th><th>包含内容</th><th>参考切片结果</th><th>操作</th></tr>
<tr><td>01_START</td><td>00A板槽量规、00B孔径量规、01舵机座、02压条×2</td><td>约{proof['plates'][0]['estimated_print_minutes']:g}分钟 / {proof['plates'][0]['filament_g']:g}g</td><td>优先打印；无支撑。打印完量一下112mm量规总长，核对整体缩放。</td></tr>
<tr><td>02_SINGLE_MIRROR</td><td>03/04夹环、05镜片托盘、06短轴、07轴颈插座、08试转座，各1件</td><td>约{proof['plates'][1]['estimated_print_minutes']:g}分钟 / {proof['plates'][1]['filament_g']:g}g</td><td>保留文件内摆放方向。夹环及07盲方孔顶部有8.4mm短桥，打印后检查并清掉毛丝。07已倒放为大端着地、细圆轴朝上，避免台肩悬空；可加外侧brim。</td></tr>
<tr><td>03_OPTIONAL</td><td>09激光45°缩口斜槽×1</td><td>约34分钟 / 16.16g，含参考支撑</td><td>可先不打印。独立小样，斜腔开支撑并在切片预览检查可清理性，不使用“仅接触底板”限制。拆掉内腔支撑后才试装模块。</td></tr></table>
<p class="small">以上为本机Bambu Studio 02.09.01.70、A1 mini 0.4mm、PLA Basic、0.20mm层高、4圈墙、25%网格填充的参考切片。时间和耗料包含该参考配置下的切片估计；实际机器、材料、brim、速度会改变结果。三盘已完成切片计算和G-code导出检查，打印文件包只交付可重新切片的模型，不附参考机器G-code。</p>
<ol><li>先打开第一盘，选择实际打印机及0.4mm喷嘴、PLA，保持比例100%。如果用其他喷嘴，重新检查细字、薄边和孔尺寸。</li><li>量规上的数字是CAD净槽/孔尺寸，不是打印后保证尺寸。00A看亚克力能否轻松插入；00B中S表示方孔、R表示圆轴颈、L表示激光圆柱，其余3.2/3.4/3.6为M3通孔。</li><li>选择最小的“可轻松装入、能正常活动”的配合，不强行挤压亚克力或镜片。孔偏小可先轻修毛边；若需要修改配合，改参数并重导对应小件，不整体缩放全部零件。</li><li>第一盘通过，再打印第二盘的一套。确认单镜结构后再考虑复制三套，避免浪费打印时间和材料。</li></ol>
<img src="零件预览与尺寸.png" alt="11种真实STL几何预览与打印包围盒尺寸">
<h2>3 / 每个零件的尺寸、数量、用途</h2>
<p>下表尺寸是<b>按已保存打印方向的外包围盒X×Y×Z</b>，单位mm。轴的90mm长度在打印时沿X方向；装配时轴线竖直。所有单件都已放到Z=0，不需要手动悬空抬高。</p>
<div class="scroll"><table><tr><th>文件 / 零件</th><th>外形mm</th><th>试打数</th><th>装配要点</th></tr>{''.join(rows)}</table></div>
<h2>4 / 舵机座怎么装</h2>
<ol><li>01框座平面朝上，把MG90S输出轴朝下放入中央开口；机身主要在框座上方，两端安装耳落在左右支承面上。</li><li>02压条分别放在两只耳朵上方，压条的长方向跨过耳朵，两端螺丝位在耳朵的前后侧；不用把M3硬塞进舵机原来的耳孔。</li><li>每根压条两颗M3×16，向下穿过01的配对孔，底面加M3螺母。先交替轻拧，确认耳朵接触稳定后停止；不要把耳朵压弯、把壳体夹紧或把压条拧裂。</li><li>框座另有48×28mm孔距的四个外部固定孔，未来接顶盖梁。现在可固定在MakerSpace试验板/夹具上；板厚不同，外部安装螺丝长度另选。</li><li>+Y边有8mm宽让线口。若实物线从端面出，可在线高于框座的位置绕向后缘，不能夹在安装耳下面。输出轴偏置和原装舵盘外形尚未定尺寸，本批不接最终轴，不打印花键。</li></ol>
<h2>5 / 一片镜面与短轴怎么装</h2>
<img src="镜片短轴试装示意.png" alt="短轴手转结构与真实模型拆解关系">
<ol><li><b>先装连接螺母。</b>03前半环的开口分合面朝向自己，从方槽内两个六角通道各放入一颗M3螺母，推到内侧止挡。此时尚未把夹环装到轴上，容易操作。</li><li><b>装镜片托盘。</b>05平背面贴在03中央凸台上，两孔对齐。两颗M3×12从托盘正面沉台穿入，拧进刚放入的螺母。螺丝头必须低于托盘贴镜片的平面；不能换成长螺丝，以免碰轴。</li><li><b>夹在方轴上。</b>把03、04两半围住06方轴，04外侧两个六角窝放M3螺母，两颗M3×20从03侧穿入。交替轻拧到不滑即可。CAD基准分缝0.4mm，实际以夹紧为准，不要硬拧到两半完全贴合。</li><li><b>装下轴颈。</b>06插入07的8.4mm方孔，插到底12mm。07圆轴颈向下插进08的Ø8.5mm盲孔，宽肩落在上方凸台；设计上圆柱尖端离盲孔底有1mm余量。</li><li><b>固定并手转。</b>先把08固定到试验板/夹具，再调整夹环高度并轻轻手转，检查夹环是否下滑、轴是否卡住、镜片有没有撞周边。此时不要用舵机强行带动未确认的连接。</li><li><b>最后贴镜片。</b>确认托盘螺丝头沉平，再用镜片自带背胶试贴；镜片底边靠底托，两侧留余量。收到实物后确认背胶能粘住此打印材料；不要在镜片正面钻孔。试转座是低速塑料接触，不等同于已验证的滚珠轴承性能。</li></ol>
<h2>6 / 这套试装要用几颗螺丝</h2>
<p>从已有或MakerSpace的M3标准圆柱头螺丝、螺母取少量即可；下面是装一套样机的数量，不是让你再买整包。</p>
<table><tr><th>位置</th><th>螺丝</th><th>螺母</th><th>说明</th></tr>
<tr><td>舵机两根压条</td><td>M3×16：4颗</td><td>M3：4颗</td><td>实物耳厚、垫片改变所需长度，先检查余量。</td></tr>
<tr><td>镜片两半夹环</td><td>M3×20：2颗</td><td>M3：2颗</td><td>螺母在04外侧窝。</td></tr>
<tr><td>托盘连接03</td><td>M3×12：2颗</td><td>M3：2颗</td><td>螺母先放在03内部；螺丝头进05的Ø6.4×3.4mm沉台。</td></tr>
<tr><td><b>以上合计</b></td><td><b>8颗螺丝</b></td><td><b>8颗螺母</b></td><td>不含把框座/底座固定到你试验板上的螺丝，试验板厚度尚未知。</td></tr></table>
<p>模型采用M3通孔Ø3.4mm、标准M3螺母槽对边5.8mm。镜片托盘沉台按头径约5.5mm、头高约3mm的常见M3圆柱头设计；其他螺丝头型须先量。托盘用M3×12时，理论螺丝尖端离8mm方轴0.8mm；不能任意加长。</p>
<h2>7 / 激光槽为什么单独标“可选试配”</h2>
<p>09的外形为60×32×38.364mm，45°指<b>相对水平面向下45°</b>。内部空腔净宽17mm、PCB段沿光轴约28mm、法向净高11mm，后端开放；前段为Ø6.4mm圆柱座，缩到Ø3.6mm短出光孔，径向承托台阶1.4mm。所有出光孔都沿同一45°光轴连通，模型用Ø3.0mm直圆柱检查过通路，没有被底板挡住。</p>
<p>这只是拿来验证你的缩口想法，<b>不是已经确认匹配你Amazon模块的最终槽</b>。依据是<a href="https://ruelectronics.com/files/Laser%20head%20sensormodule%20KY0008-f6c0ab73e039bc05ab4120cee5808a41.pdf">KY-008厂家同类资料</a>的15×24mm板外形参考；具体圆柱直径、板上圆柱高度、出光轴偏置、排针位置和焊点仍要量你的实物。支撑清干净后先断电试装，插不进去就调整这一个小件，别硬塞或为它先打大顶盖。模块滑入后仍需简单防退片；本小样未包括最终防退和防潮结构。</p>
<p>没有透明窗意味着水汽可进入，缩口孔不能隔雾，也不能作为激光防护。此槽未验证实际激光在镜片转动全过程的出射方向。</p>
<h2>8 / 已完成的验证与仍需实物确认的项目</h2>
<p><b>已完成：</b>11个单件均为一个封闭实体；法向一致、体积为正；STL导出后重读尺寸一致；3MF单位为millimeter，各盘零件不重叠且放在Z=0。七组指定组件做了相交体积检查：轴与插座、夹环与轴、托盘与连接座、圆轴颈与承托座等没有穿模。三盘完成了本机Bambu Studio参考切片。</p>
<p><b>仍需确认：</b>打印机的孔收缩/象脚、安装耳实物厚度、镜片边长和背胶、实际夹持力、低速摩擦、完整轴长、镜片倾角与运动碰撞、舵盘连接、防潮，以及实际光路。网格检查通过不能代替这些实物测试。</p>
<p>包内可查看<a href="尺寸与网格检查.json">尺寸与网格检查</a>、<a href="Bambu切片验证.json">Bambu切片记录</a>。可修改的建模生成源文件在<code>源文件/build_print_parts.py</code>，尺寸定义在各零件建模段，修改时须同步所有配合件并重新验证；直接打印只需STL/3MF，无需安装Python。</p>
</main></html>'''
(OUT/'先看这里_打印与装配说明.html').write_text(s)
txt='''光雾装置首批试打V1（2026-11-23）

1. 先在Bambu Studio打开3MF/01_START_fit_and_servo.3mf。
2. 选择实际打印机和PLA，模型单位毫米，比例100%，不要把整套缩放来补偿孔径。
3. 第一盘：板槽量规、孔径量规、MG90S承托座和两根压条；参考约71分钟、38g。
4. 第二盘：一个镜片托盘、两半夹环、90mm短轴、圆轴颈插座、塑料试转座。先手动试转；不是最终舵机驱动总成。
5. 第三盘激光槽可先不打印：它是45度倾角的试配小样，内部尺寸尚未和你的Amazon实物核对，切片需检查支撑。
6. 完整图文和螺丝数量见“先看这里_打印与装配说明.html”。

全部11种STL为封闭单实体；三盘都完成Bambu Studio参考切片。3MF只含几何，不带机器专用G-code。
实物未到，因此不能保证一次适配；先试小件，整座城市、最终轴长和原装舵盘连接件待实测后确认。
'''
(OUT/'START_先读我.txt').write_text(txt)
# Keep machine-independent deliverables only. The local validation G-code stays in work/.
manifest={str(p.relative_to(OUT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='文件校验SHA256.json'}
(OUT/'文件校验SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
zip_path=ROOT/'outputs'/'光雾装置_首批试打_V1.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file():z.write(p,arcname=str(Path(OUT.name)/p.relative_to(OUT)))
print(json.dumps({'zip':str(zip_path),'bytes':zip_path.stat().st_size,'files':len(manifest)+1,'slice_reference':proof['plates']},ensure_ascii=False,indent=2))
