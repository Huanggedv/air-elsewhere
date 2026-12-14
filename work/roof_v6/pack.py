from pathlib import Path
import ast
import json
import zipfile

root = Path(__file__).resolve().parents[2]
out = root / 'outputs/V6_抽象方块顶盖'
work = root / 'work/roof_v6'
v5 = root / 'outputs/城市顶盖_V5_含三激光槽'

# Reuse the verified printer-native 3MF writer and the V5 object arrangements.
package_script = root/'work/roof_v5/arrange_v5.py'
text = package_script.read_text()
header = text[:text.index('manifest=make(')]
header = header.replace('outputs/城市顶盖_V5_含三激光槽','outputs/V6_抽象方块顶盖')
header = header.replace('尺寸与配合检查_V5','尺寸与配合检查_V6')
header = header.replace('Ambient City V5 X2D 0.4 - 0.28 Shell','Ambient Blocks V6 X2D 0.4 - 0.28 Shell')
namespace = {'__file__':str(package_script)}
exec(compile(header, str(package_script), 'exec'), namespace)
make = namespace['make']
plan = namespace['plan']

single = [('C02_city_roof_V5', 0, 12, 12),
          ('C06_L1_service_cap', 0, 11, 191),
          ('C06_L2_service_cap', 0, 57, 191),
          ('C06_L3_service_cap', 0, 111, 191),
          ('C03_service_hat_V5', 0, 161, 191)]
one = make(out/'V6_顶盖与四个检修盖_X2D.3mf', single, ['V6 方块顶盖与四个检修盖'])
full = make(out/'V6_完整三盘_X2D.3mf', plan, ['01 底座与承重桥', '02 方块顶盖与激光仓盖', '03 舵机盖与走线配件'])
(work/'plate_manifest.json').write_text(json.dumps({'replacement':one,'full':full},indent=2,ensure_ascii=False))
for name in ['V6_顶盖与四个检修盖_X2D.3mf','V6_完整三盘_X2D.3mf']:
    with zipfile.ZipFile(out/name) as f:
        assert f.testzip() is None
        settings = json.loads(f.read('Metadata/project_settings.config'))
        assert 'X2D' in settings['printer_settings_id']
print('Saved the five-piece replacement plate and the full three-plate project.')
