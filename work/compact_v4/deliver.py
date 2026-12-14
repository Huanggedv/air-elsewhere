from pathlib import Path
import json,zipfile,shutil,hashlib,math
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'outputs/小型版_200x160_V4';WORK=ROOT/'work/compact_v4'
r=json.loads((WORK/'sliced_final3/result.json').read_text());assert r['return_code']==0 and len(r['sliced_plates'])==2
rows=[]
for pl in r['sliced_plates']:
 assert not pl['warning_message'];rows.append({'plate':pl['id'],'seconds':pl['total_predication'],'grams':sum(a['total_used_g'] for a in pl['filaments'])})
shutil.copy2(WORK/'sliced_final3/result.json',OUT/'切片验证结果.json')
sec=sum(a['seconds'] for a in rows);g=sum(a['grams'] for a in rows)
def fmt(t):return f'{int(round(t/60))//60}小时{int(round(t/60))%60:02d}分'
# Reference parts are only for repeatable clearance checks, not additional prints.
ref=OUT/'源文件/reference_parts';ref.mkdir(exist_ok=True)
for code in ['03_square_shaft_clamp_front','04_square_shaft_clamp_back','05_mirror_tray_50p8']:
 shutil.copy2(ROOT/'outputs/光雾装置_两盘合并_V2/STL'/(code+'.stl'),ref/(code+'.stl'))
# Native mm vector templates, with kerf correction deliberately left to the cutter.
cut=OUT/'亚克力切割模板';cut.mkdir(exist_ok=True)
def svg(name,w,h,items):
 head=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">\n<g fill="none" stroke="black" stroke-width="0.05">\n'
 (cut/(name+'.svg')).write_text(head+'\n'.join(items)+'\n</g></svg>\n')
bottom='<rect x="0" y="0" width="200" height="160"/>'
holes=[f'<circle cx="{x}" cy="{y}" r="1.7"/>' for x,y in [(8,8),(192,8),(8,152),(192,152)]]
svg('01_乳白底板_200x160_4孔',200,160,[bottom,*holes])
svg('02_乳白扩散板_164x130',164,130,['<rect x="0" y="0" width="164" height="130"/>'])
svg('03_前后透明板_184x136_切两片',184,136,['<rect x="0" y="0" width="184" height="136"/>'])
svg('04_左右透明板_140x136_切两片',140,136,['<rect x="0" y="0" width="140" height="136"/>'])
svg('05_一张12英寸乳白板排料',304.8,304.8,['<rect x="2" y="2" width="200" height="160"/>',*[f'<circle cx="{x+2}" cy="{y+2}" r="1.7"/>' for x,y in [(8,8),(192,8),(8,152),(192,152)]],'<rect x="2" y="166" width="164" height="130"/>'])
readme=f'''# 小型结构试装版 V4：200 × 160 × 235 mm

所有结构螺丝继续采用 M3。模型和 3MF 都是毫米、1:1；不要在 Bambu Studio 中整体缩放。

## 这次交付的范围

这是缩小后的外壳和安装空间试装版，不是全部零件已定稿的整机。已提供一体开底底座、一体空心城市顶盖、可拆维修楼顶帽、4个底脚和镜轴承重桥。轴、夹环、镜片托盘继续沿用原来试打的尺寸，不重复放进两盘。主楼保留原 56×36 MG90S 安装框的 M3 孔距48×28和±2mm横向调整余量。

激光斜槽、最终舵盘—方轴连接头、最终轴长度、完整上部防潮和走线固定还未定稿，不在本套打印件中。屋顶维修楼有8×6mm出线口，底座背面有30×14和20×12mm出线口。屋顶到基座的电线拟沿后侧外部走，需用现有跳线延长；这一条线固定结构未包含。不要把本套理解为装上全部电子件就能立即运行。

建议先打印第1盘核对实际占位和板槽；第2盘可在确认上部激光安装方案后再打印。这样可避免先打完一个仍需改激光座的顶盖。

## 大小变化

旧版主体约328×228mm、含脚总高约319.4mm。新版为200×160×235mm，含3mm底板和6mm脚；顶盖最高点在底座零点上方226mm。占地减少约57%，整体包络体积减少约69%。高度未减半，因为三片50.8mm镜片、原夹环和舵机都不缩小。这是目前按现成镜片与80mm灯板排出的紧凑方案，不宣称数学上的绝对最小尺寸。

## 两盘实际切片结果

机型：Bambu Lab X2D 0.4mm；黑色 PLA；0.28mm层高；2圈墙；5%填充；主要外壳外侧8mm brim；正常支撑。项目里已保存设置。小件为3圈墙、无brim。普通城市小楼有1.2mm壁及收口顶，已几何挖空，并非把实心楼仅改成5%填充。

|盘|内容|切片估算|材料估算|
|---|---|---|---|
|1|底座×1、维修顶帽×1、底脚×4|{fmt(rows[0]['seconds'])}|{rows[0]['grams']:.0f}g|
|2|城市顶盖×1、镜轴承重桥×1|{fmt(rows[1]['seconds'])}|{rows[1]['grams']:.0f}g|
|合计|5种、8件|{fmt(sec)}|{g:.0f}g|

旧四盘同机型估算约18小时17分；新版约减少58%时间。上述为切片估算，实际耗时随学校机器、材料和校准过程变化。本项目不包含直接发送打印的G-code，请在学校的 Bambu Studio 中重新切片并查看首层和支撑。所有物体在248×248mm以内，主要外壳200×160mm，已留brim空间。缩小和减少大平板有助于降低翘边风险，但没有实物打印成功保证。

## 亚克力：都用原来买的3mm板

|位置|净切尺寸（mm）|数量|
|---|---|---|
|前后透明板|184×136×3|2|
|左右透明板|140×136×3|2|
|底部乳白承托板|200×160×3|1|
|LED乳白扩散板|164×130×3|1|

底板有4个Ø3.4mm孔；从左前角起孔心坐标为(8,8)、(192,8)、(8,152)、(192,152)。前后板各从原6×12英寸透明板切一片；左右板各从原6×8英寸板切一片。底板和扩散板可从一张12×12英寸乳白板排出，附有1:1 SVG。切割模板没有加入刀缝补偿，由MakerSpace按机器设置补偿；不需要把整块原料边缘再切一次。

扩散板原计划170mm宽，经过实际插入路径检查后收窄到164mm，避开左侧承重桥螺母凸台；这是最终模板尺寸。装板前先不要装承重桥，可从上方平着放入。板槽名义宽3.4mm，深约6mm；先用小板角试入，打印误差可能需要清理槽口。3mm板和1/8英寸实际3.175mm板不完全相同：若实物偏厚，先试插，不要硬压。

## 分层布置与实际安装顺序

1. 清除支撑，检查槽口、M3孔及螺母槽。螺母槽中的打印支撑必须先清理，不能靠螺丝硬压进去。
2. 在底座4个角垫放入M3六角螺母。底脚通过M3×16螺丝和3mm底部乳白板锁到底座；底脚同时固定底板。不再打印大面积底板。
3. LED板放在干区左侧，约x20–100、y40–120；背部用MakerSpace现有双面胶/固定材料贴到绝缘底板，灯珠面朝上。电路预留在右侧前部86×60mm区，面包板和Feather按上下堆叠占位，不能把两块板当成左右平铺都能放下。ESP32和电容、缓冲器的最终接线另按电路图核对。
4. 放入164×130mm乳白扩散板，位置x20–184、y15–145、z44.8–47.8。板下保留约30mm光学混光空间（按灯板总高15mm预留计算）；更薄灯板的距离更大。灯主要照亮左侧镜片下方，不能保证整200×160mm底面绝对均匀。均匀程度要用实际灯板、板材透过率和亮度试光。
5. 扩散板上方需要一整张连续、可折起边缘的防水接水层；可用已有合适硅胶/PET片等材料。保持透明/半透明以便出光，边缘向上折且导走冷凝水。不要给这层随意穿孔。单纯放一片乳白板并不能自动密封整个底座。
6. 承重桥装在x10–110、y65–95，上表面z60。左端两颗M3×12锁到机壳的螺母槽；右侧整体打印的脚坐在扩散板上方，下面留0.4mm接水层空间，并把荷载传到下方竖隔板附近。右脚不用穿透接水层打螺丝。原轴座用4颗M3×12及螺母固定在桥上，22×22孔距；在安装整桥前先把轴座的4颗螺母装好。
7. 镜片中心暂定z91/120/149，原方轴夹环保持8mm接口及0.4mm设计缝。三层方向0°/180°/0°，不是120°；方轴接口不能直接任意旋转120°套入。几何检查覆盖±20°整体摆动。普通MG90S按有限角度往复控制，不作为无限连续旋转电机。
8. 水盒放在扩散板上的右后方，不和LED、电路共处下层。预留空间80×80×120mm；用于排布的独立容器目标外形≤74×74×110mm，目标位置x110.5–184.5、y70.5–144.5。容器必须本身可靠防水，可先用合适现成小容器。未给出防水水盒打印模型，也不把普通FDM打印件当成已经防水。实际可用水深还要等雾化头实物/说明书确认后调整。
9. 四片透明板插入下槽，最后套上顶部。顶盖的舵机安装框和耳朵压条继续使用原测试件；M3固定的是框架，不强行把M3塞入舵机原有较小耳孔。激光固定和反射路径尚未锁定，须先完成后再开启激光测试；普通透明亚克力不能作为激光防护罩。

所有电源适配器均留在盒外。5V灯板/舵机电源和24V雾化器电源按各自额定值使用，不因为盒子缩小而合并电压。

## M3和试打印反馈

结构通孔Ø3.4mm；六角螺母槽对边5.8mm，深约2.8–2.9mm，配普通M3螺母。螺丝选用清单：底板/4脚M3×16共4颗；承重桥左端M3×12共2颗；轴座与桥M3×12共4颗。舵机框M3×16共4颗，最终仍需按原框、垫片叠厚检查露出长度。以上只列本版结构连接，不重复计算原镜托、夹环螺丝和舵机原厂舵盘小螺丝。M3直径统一并不表示所有位置使用同一长度。

你照片中的夹环本来需要留夹紧余量，不应以两半完全合缝作为合格条件。把支撑残留清理后，装两颗螺丝交替轻拧，检查是否能防止轴向下滑和相对转动。此版保留已试装的夹环/轴配合，不仅凭照片把槽再放大。轴座能转也不等于最终晃动已合格，需装上镜片再检查。

## 已核对的来源与不确定尺寸

- [已购BTF 8×8灯板](https://www.amazon.com/dp/B088BTSPYD)：所选64灯规格80×80mm。标题中的256 pixels是混合变体标题，不能按256颗设计。
- [已购2英寸镜片](https://www.amazon.com/dp/B096S9GRTH)：约50.8×50.8mm，页面厚度0.04英寸约1.0mm；沿用51.6mm托盘开口。
- [已购Flagmax雾化头](https://www.amazon.com/dp/B07VXF331P)：商品页确认直径4.6cm、24V，含适配器。没有核实到机身高度和数字化工作水深；5.12×3.07×2.52英寸是包装尺寸，不能据此做水盒。
- [TowerPro MG90S](https://towerpro.com.tw/product/mg90s-3/)：机身22.8×12.2×28.5mm。左右安装耳有额外宽度，使用原测试安装框，不把机身长宽直接当成安装孔距。
- [Adafruit Feather ESP32 V2 P5400](https://www.adafruit.com/product/5400)：用户现有板型。电路区按面包板包络83×55×10mm及Feather上下占位预留，非所有品牌面包板实测保证。
- KY-008暂按每只35×22×20mm安装空间考虑，未从已购页确认其准确PCB/端子尺寸；所以还没有固化激光座。

## 检查范围

5种STL均为单一闭合实体、法向一致、正体积。已检查透明板、扩散板最终位置及垂直插入路径、承重桥、原夹环和镜托的名义碰撞；已检查镜架±20°、41个采样角度与外壳/水盒预留空间的碰撞。两盘均成功切片且切片结果没有对象警告。没有做水密、负载寿命、实物激光光路或整机装配试验。

“源文件/reference_parts”仅用于复现原镜架的避让计算，不表示还要额外打印这些参考STL。Python源文件需numpy、trimesh、manifold3d，可独立运行；打印只需打开01号3MF。
'''
(OUT/'00_先读_尺寸与试装说明.txt').write_text(readme)
# A compact machine-readable summary and hashes for traceability.
info={'machine':'Bambu Lab X2D 0.4 nozzle','plate_count':2,'parts_count':8,'rows':rows,'seconds_total':sec,'grams_total':g,'status':'structural fit prototype; laser seats/horn coupler pending','stl_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'STL').glob('*.stl')}}
(OUT/'切片时间与版本.json').write_text(json.dumps(info,ensure_ascii=False,indent=2))
print(json.dumps(info,ensure_ascii=False))
