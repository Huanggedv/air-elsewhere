from html import escape
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image, ImageOps

work = Path(__file__).resolve().parent
root = work.parents[2]
library = Path.home() / 'Pictures/Photos Library.photoslibrary/resources/derivatives'
stage = work / 'Air, Elsewhere - Final Assembly and Tuning'
assets = stage / 'assets'
assets.mkdir(parents=True, exist_ok=True)

photos = {
    'sketch': '22444440-EE19-4653-B8B5-C10F89F7BB27',
    'cut': '36D16D14-2092-4D01-BD3A-E111C34047E4',
    'fit': '53D04B8E-FCEB-455B-8F3F-32B42AA3D971',
    'bridge': 'EDCACB82-3C18-46B2-88D0-477485BDF519',
    'interior': '319039B0-9CEB-4B4A-820D-66394E6CD975',
    'wiring': '77253EF7-8D66-4CE5-AEA8-154224F41644',
    'plug': 'AFE5C0C0-B773-426B-BB4D-1AA1E54B3C78',
    'dry': 'C68C9409-99DC-4D92-B3A8-623F3B33EBB7',
    'warm': 'F5EA4CF8-29FD-4D69-AE55-631835E1D94B',
    'cool': '8947E3A9-D4A5-48B3-A8AE-93ED633A63A6',
    'mist': '7C6A6BC5-4E73-492A-BAA7-5C9D997B127F',
    'condensation': 'D42B9A2A-23BF-443A-9BF2-5A435F435A0D',
}
def load(key):
    uid = photos[key]
    with Image.open(library/uid[0]/f'{uid}_1_105_c.jpeg') as original:
        return ImageOps.exif_transpose(original).convert('RGB')

def embed(name, alt, caption):
    return f'<p><img src="assets/{name}" alt="{escape(alt,quote=True)}"></p>\n<p><em>{escape(caption)}</em></p>\n'

def single(key, alt, caption):
    name = f'{key}.jpg'
    image = load(key)
    image.thumbnail((1350,1000), Image.Resampling.LANCZOS)
    image.save(assets/name,quality=88,optimize=True)
    return embed(name,alt,caption)

def pair(keys, name, alt, caption):
    frames = []
    gap = 14
    for key in keys:
        frame = load(key)
        frame = frame.resize((round(frame.width*620/frame.height),620),Image.Resampling.LANCZOS)
        frames.append(frame)
    canvas = Image.new('RGB',(sum(frame.width for frame in frames)+gap,620),'#f3f1eb')
    x = 0
    for frame in frames:
        canvas.paste(frame,(x,0))
        x += frame.width + gap
    canvas.thumbnail((1480,620),Image.Resampling.LANCZOS)
    canvas.save(assets/name,quality=89,optimize=True)
    return embed(name,alt,caption)

def diagram(source, output, alt, caption):
    with Image.open(root/'outputs'/source) as image:
        image = image.convert('RGB')
        image.thumbnail((1250,920),Image.Resampling.LANCZOS)
        image.save(assets/output,optimize=True)
    return embed(output,alt,caption)

html = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Air, Elsewhere — Final Assembly and Tuning</title></head><body>
<h2>November 30, 2026 · Fabrication · Cutting the acrylic and fitting the enclosure</h2>
<p>I assembled the printed base and flat lid with the four clear acrylic panels, then test-fitted the frosted panel over the 8 × 8 LED matrix. The clear sides hold the enclosure together visually and make the mirror stack and mist chamber readable. The bottom diffuser sits only over the dry side so the right-hand reservoir can reach the lower floor.</p>
'''
html += pair(('sketch','cut'),'sketch-and-cut.jpg',
             'Pencil sketch of the enclosure and an acrylic panel being cut',
             'Left: a workshop sketch of the base and upright elements. Right: cutting a masked acrylic panel from the 1:1 outline.')
html += '''<p>The first 90 × 130 mm diffuser left a visible strip at one edge in the printed frame. I widened the cutting outline to 95 × 131 mm and added two relief notches around the bridge mounting tabs. Seeing the masked acrylic against the print made it possible to distinguish the diffuser’s usable opening from the outer frame. I kept the panel specification as frosted acrylic so the surface finish was the part of the material choice that mattered to the light.</p>
'''
html += pair(('fit','bridge'),'diffuser-and-bridge.jpg',
             'Masked diffuser being checked against the base and the shaft bearing bridge above the exposed LED matrix',
             'Left: dry fit of the masked diffuser at the edge of the frame. Right: the printed bridge and lower shaft seat above the LED matrix.')
html += pair(('wiring','plug'),'wiring-and-connector.jpg',
             'Controller in the base and a close view of the three-wire servo connector',
             'Left: the LED matrix and breadboard packed into the base. Right: the servo connector being checked before the enclosure was closed.')
html += single('dry','Assembled enclosure on the workshop bench before the mist run',
               'The dry assembly on the workshop bench. The flat top kept the servo and the optical mounts accessible during debugging.')

html += '''<h2>November 30, 2026 · Integration · First full light-and-mist run</h2>
<p>By the end of the evening, the enclosure, LEDs, mirror stack and mist reservoir were assembled and the light-and-mist effect was visible. The side-by-side layout kept the reservoir on the right and the light under the frosted panel on the left. The printed bridge carries the mirror shaft separately above the same area. I compared the assembled parts with the chamber open and then with the clear panels in place.</p>
'''
html += single('interior','Open chamber showing the square reservoir, frosted diffuser and mirror stack',
               'Open-chamber check. The frosted panel covers the dry-side light source while the removable reservoir occupies the opposite bay.')
html += single('mist','The full enclosure lit blue and magenta during the first mist test',
               'Late-evening integration test. The blue light spreads through the lower chamber, and the mist makes narrow red reflections visible.')
html += pair(('warm','cool'),'mist-color-comparison.jpg',
             'Two close views of the mist chamber under warmer and cooler lighting',
             'Two moments from the same evening test. The warmer glow reads as a lit volume. In the blue state the red reflections separate sharply from the background.')
html += '''<p>The largest visual difference came from adding mist: the light occupied space in front of the mirror instead of only reading as a bright patch at the base. Droplets were already visible on the acrylic, which helped me see where the air was moving and where condensation gathered. I treated this run as evidence of the assembled effect and left any longer-duration condensation and reflected-light checks for a separate run.</p>
'''
html += single('condensation','Monochrome close-up of condensation on the clear enclosure wall',
               'Condensation on the acrylic after the mist run. The droplets are easier to see in the monochrome photograph.')

html += '''<h2>December 1, 2026 · Microelectronics · Tuning the column and saving the exhibit settings</h2>
<p>With the display assembled, the mirror movement was difficult to see. Shortening the cycle twice made the servo command faster, but watching the horn and the square column separately showed that speed alone was not the issue. In an early check, the horn turned while the column did not visibly follow. That pointed me toward the connection between the horn, the slotted drive fork and the square shaft.</p>
'''
html += diagram('V6_简装方盒/V6_舵机与方轴装配图.png','servo-to-shaft.png',
                'Section through the servo, double-arm horn, drive fork and square column',
                'The mechanical path I checked: the servo moves its double-arm horn, the fork transfers that movement to the square shaft, and the bottom bearing supports the shaft.')
html += '''<p>I ran short movement tests with the laser modules disconnected, comparing the narrower and widest available test settings. The final exhibit firmware stores the widest tested command range, from 1,300 to 1,700 µs around the 1,500 µs center. I limited the cycle to about 12 seconds at its fastest so the wider sweep would stay at the pace used in the bench test. These pulse values record the servo commands. The actual movement of the column depends on how the coupling is seated.</p>
<p>After uploading, I checked that the Feather restarted into the four-day offline loop with mirror motion enabled. It uses 96 saved hourly samples and starts automatically after about three seconds. The USB connection stays available for browser controls, and automatic playback is stored on the board for an exhibit setup with its own power.</p>
</body></html>
'''
target = stage/'Air, Elsewhere - Final Assembly and Tuning.html'
target.write_text(html,encoding='utf-8')
archive = work/'Air, Elsewhere - Final Assembly and Tuning.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as bundle:
    for file in sorted(stage.rglob('*')):
        if file.is_file():
            bundle.write(file, file.relative_to(work))
with ZipFile(archive) as bundle:
    assert bundle.testzip() is None
    assert len(bundle.namelist()) == 10
assert html.count('<h2>') == 3 and html.count('<img ') == 9
print(archive)
print('12 original photos, 9 visual blocks including 1 assembly drawing, 3 dated entries.')
