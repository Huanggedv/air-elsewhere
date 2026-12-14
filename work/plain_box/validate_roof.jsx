#target illustrator
var log = File("/Users/chloe_huang/Documents/Codex/2026-11-22/files-mentioned-by-the-user-tdf/work/plain_box/roof_illustrator_check.txt");
log.open("w");
try {
    var doc = app.open(File("/Users/chloe_huang/Documents/Codex/2026-11-22/files-mentioned-by-the-user-tdf/work/plain_box/roof_illustrator_check.svg"));
    try {
        var bounds = doc.pathItems[0].geometricBounds;
        var count = 0, width = 0, height = 0;
        for (var i = 0; i < doc.pathItems.length; ++i) {
            var p = doc.pathItems[i];
            if (p.stroked && p.strokeWidth > 0.1) count++;
            var b = p.geometricBounds;
            if (b[2] - b[0] > width) {
                width = b[2] - b[0];
                height = b[1] - b[3];
            }
        }
        log.writeln("Visible paths " + count + " of " + doc.pathItems.length);
        log.writeln("Contour in mm " + width * 25.4 / 72 + " x " + height * 25.4 / 72);
        if (count !== 19 || Math.abs(width * 25.4 / 72 - 200) > 0.02 ||
                Math.abs(height * 25.4 / 72 - 160) > 0.02)
            throw new Error("Unexpected imported paths or scale");
        var opts = new ExportOptionsPNG24();
        opts.transparency = false;
        opts.artBoardClipping = true;
        opts.horizontalScale = 150;
        opts.verticalScale = 150;
        doc.exportFile(File("/Users/chloe_huang/Documents/Codex/2026-11-22/files-mentioned-by-the-user-tdf/work/plain_box/roof_illustrator_preview"), ExportType.PNG24, opts);
        log.writeln("OK");
    } finally {
        doc.close(SaveOptions.DONOTSAVECHANGES);
    }
} catch (error) {
    log.writeln("ERROR: " + error);
} finally {
    log.close();
}
