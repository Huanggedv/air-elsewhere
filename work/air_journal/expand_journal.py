from html import escape
from pathlib import Path
import re
from shutil import copy2
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageOps

work = Path('work/air_journal')
original = work/'import/Air, Elsewhere - Process Journal'
stage = work/'expanded/Air, Elsewhere - Full Journal'
assets = stage/'assets'
assets.mkdir(parents=True, exist_ok=True)
for image in original.joinpath('assets').iterdir():
    copy2(image, assets/image.name)
html = next(original.glob('*.html')).read_text()
html = html.replace('<h1>Air, Elsewhere</h1>', '<h1>Project 2 · Air, Elsewhere</h1>')
# A standalone caption paragraph imports once in Notion.
html = re.sub(r'<figure>(<img[^>]+>)<figcaption>(.*?)</figcaption></figure>', r'<p>\1</p>\n<p><em>\2</em></p>', html)

def diagram(name, source, alt, caption):
    with Image.open(Path('outputs')/source) as im:
        converted=ImageOps.contain(im.convert('RGB'), (1700,1700))
        converted.save(assets/(name+'.jpg'), quality=94, optimize=True)
    return f'<p><img src="assets/{name}.jpg" alt="{escape(alt)}"></p>\n<p><em>{escape(caption)}</em></p>\n'

def before(heading, contents):
    global html
    match = re.search(r'<h2>[^<]*'+re.escape(heading)+r'[^<]*</h2>', html)
    assert match, heading
    html = html[:match.start()]+contents+'\n'+html[match.start():]

before('Planning separate tests',
    '<h3>How the layers fit together</h3>\n'
    '<p>The initial section set the load path and the viewing path. The base carried the enclosure and electronics. The light entered the chamber through the diffuser, while the lower shaft support and roof-mounted motor defined the rotating axis. This made access above and below the chamber a design constraint from the start.</p>\n'
    +diagram('early-layers','结构图01-机械与分层.png','Early mechanical section and layered enclosure diagram','November 22. Early mechanical section showing the base, viewing chamber, mirror shaft and top assembly. This is the planning version; later drawings document the changes.')
    +diagram('early-base','结构图03-底座放大装配.png','Early expanded base assembly drawing','Early base assembly. This view helped identify where fasteners, feet and service access would compete for space.'))

before('Splitting the base after print failures',
    '<h3>Three reasons to revise the print</h3>\n'
    '<p>The next CAD studies reduced the independent components, then hollowed bulky parts to reduce material. The priority shifted to smaller, repeatable parts and replaceable assemblies. On the test pieces I could handle the square interface and inspect the fastener clearance before risking a longer enclosure print.</p>\n'
    +diagram('v2-integrated','第二批_一体简化_V2/一体化结构预览.png','V2 simplified integrated prototype print preview','V2 grouped more of the geometry into integrated parts. This was a CAD and slicing study.')
    +diagram('v3-lightweight','第二批_轻量空心_V3/轻量化结构预览.png','V3 hollowed component and print arrangement preview','V3 opened volumes where they did not need to be solid. It was a lighter manufacturing proposal.')
    +diagram('v4-compact','小型版_200x160_V4/02_尺寸与内部布局.png','Compact V4 envelope and internal layout drawing','V4 fixed the physical footprint at 200 × 160 mm and let me compare the stack-up and component layout before the V6 base was split.'))

before('Making the mirror drive serviceable',
    '<h3>Roof and access</h3>\n'
    '<p>I modeled a more irregular block roof as another way to keep the city reference and conceal hardware. It also added long prints and made access to the mechanism harder. The plain lid became the practical prototype: I could align the motor and shaft, reach the connection and open the chamber without committing to another roof print. The printed lid retained the rear cable notch and a common mounting footprint.</p>\n'
    +diagram('block-roof','V6_抽象方块顶盖/V6_方块顶盖预览.png','Abandoned sculpted block roof variation','November 24. The abstract block roof explored wider and narrower volumes. The working prototype moved on to a flat, removable lid.')
    +diagram('flat-lid-layout','V6_简装方盒/V6_简装平顶安装位置.png','Flat lid drawing showing its mounting and service layout','Flat lid plan. I used the printed layout to distinguish mounting holes from the larger opening that the moving horn needed.')
    +'<h2>November 27, 2026 · Fabrication · Matching the acrylic to the printed slots</h2>\n'
    '<p>The enclosure stayed at a 200 × 160 mm footprint. The acrylic cut outlines used the slot geometry and the way two perpendicular panels meet at each corner. The original panel rectangles interfered in the model with 1/8-inch material, so the corrected outlines reduced the shared height to 135.6 mm and trimmed the front and side widths independently.</p>\n'
    '<table><thead><tr><th>Part</th><th>Cut or printed size</th><th>Fit decision</th></tr></thead><tbody>'
    '<tr><td>Front and back clear panels</td><td>183.6 × 135.6 mm</td><td>Width sized for the long slots and adjacent side panels.</td></tr>'
    '<tr><td>Left and right clear panels</td><td>139.4 × 135.6 mm</td><td>Shared height with the front and back. Short edges fit a different opening.</td></tr>'
    '<tr><td>Flat printed lid and bottom plate</td><td>200 × 160 × 3 mm nominal</td><td>The bottom plate could be printed in two overlapping pieces. The top stayed removable.</td></tr>'
    '<tr><td>Earlier full-width diffuser</td><td>164 × 130 mm</td><td>Used before the reservoir took a dedicated space below the display.</td></tr>'
    '<tr><td>Revised dry-side diffuser</td><td>90 × 130 mm</td><td>Left-side light diffusion with the right side open for the separate reservoir.</td></tr>'
    '</tbody></table>\n'
    '<p>I kept the cut files at 1:1 and checked the actual outline in Illustrator, since the artboard and the part itself are different sizes. A 3.175 mm sheet in a 3.4 mm nominal slot leaves only 0.225 mm total clearance before print variation, so a scrap dry fit was more useful than making the cut lines tighter in CAD.</p>\n')

before('Isolating power from signal problems',
    '<h3>Mechanical sequence and access</h3>\n'
    '<p>The structural model uses an 8 × 8 × 105 mm square shaft. The servo bracket locates the body, the horn and fork transfer the rotation, and the lower support closes the load path. The three tray positions alternate around the center. For assembly I could preset the nuts before closing the clamp, tighten the tray before it hid the screw access, seat the mirror, and then center and dry-fit the drive. The lid did not have to carry the shaft weight on the motor alone.</p>\n'
    +diagram('servo-shaft','V6_简装方盒/V6_舵机与方轴装配图.png','Servo horn, drive fork and square shaft assembly diagram','Drive assembly. The drawing separates the lid-mounted servo and arm from the shaft, which makes it clear what has to be aligned before the lid is tightened.')
    +diagram('mirror-assembly','V6_简装方盒/V6_镜片与方柱装配图.png','Mirror tray, clamp collar and square column assembly diagram','Mirror assembly. The separate clamp halves and trays make each mirror level serviceable.')
    +diagram('driver-clearance','V6_简装方盒/V6_镜托挡螺丝_今晚装配图.png','Screwdriver access study for the mirror holder','I used this view to plan the order of fastening when an installed tray blocked a screwdriver.'))

before('Separating the wet and dry areas',
    '<h3>Electrical bring-up against the physical parts</h3>\n'
    '<p>My test order was serial acknowledgement, servo with the horn free, matrix white test and then the combination. The matrix has a direction: the wire must enter <code>DIN</code>. A controller reply alone could not tell me whether the data entered that end or whether the external supply connection was sound.</p>\n'
    +diagram('bench-full','V6_上手测试/V6_完整接线图.png','Earlier complete bench wiring drawing for controller, buffer, matrix and servo','Bench wiring reference. The operating sketch exercised the matrix and servo separately before the combined test.')
    +diagram('matrix-din','V6_上手测试/V6_8x8灯板_供电与DIN接线图.png','Detail showing LED input, resistor and separate power connections','Matrix-specific reference. It helped trace the data connection separately from the connector carrying power.'))

before('From a white test to a moving light field',
    '<h3>Wet-side layout and the shaft load path</h3>\n'
    '<p>The first arrangement put a small cup on the upper platform. The revised reservoir uses the depth of the base instead, at about 70 × 76 × 110 mm in the model. A removable vented lid leaves more room above the water and provides a predictable exit for mist. The diffuser stops at the edge of the dry bay so the reservoir does not obstruct the light.</p>\n'
    '<p>I kept the rear cable route separate from the electronics and tested the bridge as a removable mechanical part. The bridge spans the diffuser area and supports the lower shaft mount. One water-box 3MF export produced a slicer error, so the individual cup and lid meshes provided a simpler import path. The fit, venting and water behavior still needed to be checked with the real parts.</p>\n'
    +diagram('wet-side-routes','V6_湿区高水盒/V6_高水盒与USB走线.png','Dry-side wiring and wet-side reservoir routing study','Intermediate cable-routing study. It records the separation between the dry-side wiring and the independently routed mist cable.')
    +diagram('mirror-bridge','V6_方形湿区水盒/V6_mirror_bridge_install.png','Load-bearing bridge installation and diffuser relationship','Bridge installation diagram. The shaft support sits on its own mechanical bridge and the acrylic can continue to act as a diffuser.'))

before('Turning a one-minute demo into an exhibit loop',
    '<h3>What each test ruled out</h3>\n'
    '<table><thead><tr><th>Observation</th><th>Next check</th><th>What changed</th></tr></thead><tbody>'
    '<tr><td>Serial answered, the servo barely moved.</td><td>I tested a short alternating command on the unloaded horn.</td><td>The visible swap in position established that the motor could move before coupling it to the column.</td></tr>'
    '<tr><td>Full white stayed dark.</td><td>I traced DIN and ground, then reseated the external 5 V connection.</td><td>The next white test lit the full matrix.</td></tr>'
    '<tr><td>The first wave read almost white.</td><td>I compared a stronger copper sample with the cooler end of the palette.</td><td>The motion stayed in brightness while the color became legible.</td></tr>'
    '</tbody></table>\n')

before('References',
    '<h3>Implementation details</h3>\n'
    '<p>Each display frame blends between two adjacent recorded hours, including the transition from the last hour to the first. The servo uses an oscillation around its center; wind changes the length of the cycle while the preset command range stays bounded. The light pattern updates separately from the hourly data so the wave continues between readings.</p>\n'
    '<pre><code>apiPm25 = before.pm25 + (after.pm25 - before.pm25) * part;\napiWind = before.windKmh + (after.windKmh - before.windKmh) * part;</code></pre>\n'
    '<p>Two exhibit paths came out of the tests. The browser can connect over USB to adjust or stop the playback, and the standalone program can start its stored loop after power-on. The controller logic and USB handshake were checked. The extended assembled run with a single supply and the wet compartment remained a separate physical acceptance test.</p>\n')

target=stage/'Air, Elsewhere - Full Journal.html'
target.write_text(html)
with ZipFile(work/'Air, Elsewhere - Full Journal.zip','w',ZIP_DEFLATED) as z:
    for f in sorted(stage.rglob('*')):
        if f.is_file():
            z.write(f, f.relative_to(stage.parent))
assert len(set(re.findall(r'<img src="([^"]+)"',html)))==27
assert all((stage/name).exists() for name in re.findall(r'<img src="([^"]+)"',html))
assert len(re.findall(r'<h2>November',html))==10
print('Verified 10 dated entries and 27 images.')
