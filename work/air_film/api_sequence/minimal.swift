import AppKit
import CoreText

let outputWidth = 3840
let outputHeight = 2160
let fps = 24
let seconds = 14.0
let args = CommandLine.arguments

struct Finish {
    let matte: Int?
    let caption: Int
}

let finishes: [String: Finish] = [
    "alpha": Finish(matte: nil, caption: 0xFAFAF8),
    "warm": Finish(matte: 0xF6F5F2, caption: 0x171717),
    "near-black": Finish(matte: 0x101010, caption: 0xF5F5F2),
    "graphite": Finish(matte: 0x48494C, caption: 0xFAFAF8)
]
let finish = finishes[args[1]]!
let sampleOnly = args[2] == "sample"
let sampleStart = 5.42
let sampleSeconds = 7.0
let mirrorStart = 8.625
let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)!
let canvas = CGContext(
    data: nil, width: outputWidth, height: outputHeight, bitsPerComponent: 8,
    bytesPerRow: outputWidth * 4, space: colorSpace,
    bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
)!
canvas.translateBy(x: 0, y: CGFloat(outputHeight))
canvas.scaleBy(x: 2, y: -2)
canvas.setLineJoin(.round)
canvas.setLineCap(.round)

let fontURL = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Fonts/Repo-Medium.otf")
let repoFace = CGFont(CGDataProvider(url: fontURL as CFURL)!)!
let captionFont = CTFontCreateWithGraphicsFont(repoFace, 57, nil, nil)
precondition(CTFontCopyFamilyName(captionFont) as String == "Repo")
precondition(CTFontCopyName(captionFont, kCTFontStyleNameKey) as String? == "Medium")

func color(_ rgb: Int, _ alpha: CGFloat = 1) -> CGColor {
    CGColor(srgbRed: CGFloat((rgb >> 16) & 255) / 255,
            green: CGFloat((rgb >> 8) & 255) / 255, blue: CGFloat(rgb & 255) / 255, alpha: alpha)
}

func mix(_ a: CGFloat, _ b: CGFloat, _ t: CGFloat) -> CGFloat { a + (b - a) * t }
func clip(_ t: CGFloat) -> CGFloat { min(max(t, 0), 1) }
func ease(_ t: CGFloat) -> CGFloat {
    let x = clip(t)
    return x * x * (3 - 2 * x)
}
func blend(_ a: Int, _ b: Int, _ t: CGFloat) -> Int {
    [16, 8, 0].reduce(0) { result, shift in
        let component = mix(CGFloat((a >> shift) & 255), CGFloat((b >> shift) & 255), t)
        return result | Int(component.rounded()) << shift
    }
}
func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x, y: y) }
func rounded(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ r: CGFloat) -> CGPath {
    CGPath(roundedRect: CGRect(x: x, y: y, width: w, height: h), cornerWidth: r, cornerHeight: r,
           transform: nil)
}
func polygon(_ points: [CGPoint]) -> CGPath {
    let v = CGMutablePath()
    v.addLines(between: points)
    v.closeSubpath()
    return v
}
func fill(_ path: CGPath, _ rgb: Int, alpha: CGFloat = 1) {
    canvas.addPath(path)
    canvas.setFillColor(color(rgb, alpha))
    canvas.fillPath()
}
func stroke(_ path: CGPath, _ rgb: Int, width: CGFloat, alpha: CGFloat = 1) {
    canvas.addPath(path)
    canvas.setStrokeColor(color(rgb, alpha))
    canvas.setLineWidth(width)
    canvas.strokePath()
}
func line(_ points: [CGPoint], _ rgb: Int, width: CGFloat, alpha: CGFloat = 1) {
    let v = CGMutablePath()
    v.addLines(between: points)
    stroke(v, rgb, width: width, alpha: alpha)
}
func circle(_ center: CGPoint, radius: CGFloat, rgb: Int, alpha: CGFloat = 1) {
    let bounds = CGRect(x: center.x - radius, y: center.y - radius, width: radius * 2, height: radius * 2)
    fill(CGPath(ellipseIn: bounds, transform: nil), rgb, alpha: alpha)
}
func drawLineOfCaption(_ text: String, y: CGFloat) {
    // A dark keyline keeps the subtitle readable over bright footage in the transparent master.
    let attrs: [NSAttributedString.Key: Any] = [
        NSAttributedString.Key(kCTFontAttributeName as String): captionFont,
        NSAttributedString.Key(kCTForegroundColorAttributeName as String): color(finish.caption)
    ]
    let label = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attrs))
    let box = CTLineGetBoundsWithOptions(label, .useGlyphPathBounds)
    canvas.saveGState()
    canvas.translateBy(x: 960, y: y)
    canvas.scaleBy(x: 1, y: -1)
    canvas.textMatrix = .identity
    canvas.textPosition = point(-box.midX, 0)
    if finish.matte == nil {
        var outlineAttrs = attrs
        outlineAttrs[.strokeColor] = color(0x171717, 0.98)
        outlineAttrs[.strokeWidth] = 6.6
        let outline = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: outlineAttrs))
        CTLineDraw(outline, canvas)
        canvas.textPosition = point(-box.midX, 0)
    }
    CTLineDraw(label, canvas)
    canvas.restoreGState()
}

func renderCaption(_ lines: [String]) {
    for (index, text) in lines.enumerated() {
        let lineFromBottom = lines.count - index - 1
        drawLineOfCaption(text, y: 961 - CGFloat(lineFromBottom) * 65)
    }
}

func locator(at center: CGPoint) {
    let outline = CGMutablePath()
    let x = center.x, y = center.y
    outline.move(to: point(x, y + 72))
    outline.addCurve(to: point(x - 54, y - 5), control1: point(x - 22, y + 54), control2: point(x - 54, y + 25))
    outline.addCurve(to: point(x, y - 59), control1: point(x - 54, y - 35), control2: point(x - 30, y - 59))
    outline.addCurve(to: point(x + 54, y - 5), control1: point(x + 30, y - 59), control2: point(x + 54, y - 35))
    outline.addCurve(to: point(x, y + 72), control1: point(x + 54, y + 25), control2: point(x + 22, y + 54))
    outline.closeSubpath()
    fill(outline, 0xE7E7E7)
    stroke(outline, 0x777B83, width: 2.2)
    circle(point(x, y - 6), radius: 18, rgb: 0x797E86)
    circle(point(x, y - 6), radius: 13, rgb: 0xF5F6F8)
}

struct Projection {
    var center: CGPoint
    func at(_ x: CGFloat, _ y: CGFloat, _ z: CGFloat) -> CGPoint {
        point(center.x + 0.91 * x + 0.53 * z, center.y - y - 0.30 * z + 0.11 * x)
    }
}

func plinth(_ view: Projection, x: CGFloat, z: CGFloat, level: CGFloat, thick: CGFloat) {
    let a = view.at(-x, level, -z), b = view.at(x, level, -z)
    let c = view.at(x, level, z), d = view.at(-x, level, z)
    let bottomA = view.at(-x, level - thick, -z)
    let bottomB = view.at(x, level - thick, -z)
    let bottomC = view.at(x, level - thick, z)
    fill(polygon([b, c, bottomC, bottomB]), 0x292929)
    fill(polygon([a, b, bottomB, bottomA]), 0x3D3D3D)
    fill(polygon([a, b, c, d]), 0x606060)
    line([a, b, c], 0xBEBEBE, width: 1.2, alpha: 0.63)
}

func shaft(_ view: Projection, height: CGFloat) {
    let left = view.at(-8, 0, -7), right = view.at(8, 0, -7), side = view.at(8, 0, 7)
    let leftTop = view.at(-8, height, -7), rightTop = view.at(8, height, -7), sideTop = view.at(8, height, 7)
    fill(polygon([right, side, sideTop, rightTop]), 0x4E4E4E)
    fill(polygon([left, right, rightTop, leftTop]), 0x9C9C9C)
    line([left, leftTop, rightTop, sideTop], 0xE7E8ED, width: 1.26, alpha: 0.66)
}

func mirror(_ view: Projection, level: CGFloat, w: CGFloat, h: CGFloat, angle: CGFloat, offset: CGFloat = 16) {
    func surfacePoint(_ dx: CGFloat, _ dy: CGFloat, _ depth: CGFloat = 0) -> CGPoint {
        let shift = offset + depth
        return view.at(dx * cos(angle) - shift * sin(angle), level + dy,
                       dx * sin(angle) + shift * cos(angle))
    }
    let corners = [surfacePoint(-w, 0), surfacePoint(w, 0), surfacePoint(w, h), surfacePoint(-w, h)]
    let front = polygon(corners)
    let backing = polygon([surfacePoint(w, 0, -9), surfacePoint(w, h, -9), corners[2], corners[1]])
    let reflected = blend(0xAAAAAA, 0xD9D9D9, (1 + cos(angle * 2)) * 0.5)
    fill(backing, 0x555555)
    fill(front, reflected)
    stroke(front, 0x626262, width: 2.8)
    let inset = polygon([surfacePoint(-w + 4, 4), surfacePoint(w - 4, 4),
                         surfacePoint(w - 4, h - 4), surfacePoint(-w + 4, h - 4)])
    stroke(inset, 0xF8F8F8, width: 1.35, alpha: 0.72)
}

func enclosure() {
    let v = Projection(center: point(1209, 622))
    plinth(v, x: 131, z: 64, level: 0, thick: 34)
    shaft(v, height: 219)
    mirror(v, level: 20, w: 38, h: 55, angle: -0.38, offset: 12)
    mirror(v, level: 83, w: 38, h: 55, angle: 0.33, offset: 12)
    mirror(v, level: 145, w: 38, h: 55, angle: -0.26, offset: 12)

    let tank = [v.at(63, 0, 2), v.at(107, 0, 2), v.at(107, 84, 2), v.at(63, 84, 2)]
    fill(polygon(tank), 0x575757)
    fill(polygon([tank[1], v.at(107, 0, 42), v.at(107, 84, 42), tank[2]]), 0x3A3A3A)
    fill(polygon([tank[3], tank[2], v.at(107, 84, 42), v.at(63, 84, 42)]), 0x868686)

    let frontEdge = [v.at(-131, 216, -64), v.at(-131, 0, -64), v.at(131, 0, -64),
                     v.at(131, 216, -64)]
    let sideEdge = [v.at(131, 216, -64), v.at(131, 0, -64), v.at(131, 0, 64), v.at(131, 216, 64)]
    fill(polygon(frontEdge), 0xDDDDDD, alpha: 0.13)
    fill(polygon(sideEdge), 0xCBCBCB, alpha: 0.18)
    line(frontEdge, 0x888888, width: 1.9, alpha: 0.87)
    line(sideEdge, 0x777777, width: 1.45, alpha: 0.78)
    plinth(v, x: 135, z: 67, level: 227, thick: 12)
}

func flow(_ t: CGFloat) {
    let shift = 12 * (1 - ease(t / 0.77))
    canvas.saveGState()
    canvas.translateBy(x: 0, y: shift)
    locator(at: point(648, 492))
    let guide = CGMutablePath()
    for sign in [CGFloat(-1), 1] {
        guide.move(to: point(730, 492))
        guide.addQuadCurve(to: point(825, 492 + 25 * sign), control: point(776, 492 + 25 * sign))
        guide.addLine(to: point(939, 492 + 25 * sign))
        guide.addQuadCurve(to: point(1018, 492), control: point(983, 492 + 25 * sign))
    }
    stroke(guide, 0x8B9099, width: 2, alpha: 0.56 * ease((t - 0.35) / 0.49))
    for (index, sign) in [CGFloat(-1), 1].enumerated() {
        let travel = clip((t - 0.92 - CGFloat(index) * 0.22) / 2.64)
        let strength = sin(.pi * travel)
        circle(point(mix(797, 968, travel), 492 + 25 * sign), radius: 6, rgb: 0x4E5159, alpha: strength)
    }
    enclosure()
    canvas.restoreGState()
}

func ledMatrix(_ t: CGFloat) {
    let tint = blend(0x517EFF, 0xFF7F45, ease((t - 0.85) / 1.78))
    let x: CGFloat = 736, y: CGFloat = 283
    let rim = rounded(x, y + 7, 448, 448, 35)
    let top = rounded(x, y, 448, 448, 35)
    fill(rim, 0x191919)
    fill(top, 0x383838)
    stroke(top, 0xA3A3A3, width: 1.3, alpha: 0.87)
    let plate = rounded(x + 24, y + 24, 400, 400, 24)
    fill(plate, 0x1A1A1A)
    for row in 0..<8 {
        for column in 0..<8 {
            let cellX = x + 46 + CGFloat(column) * 46.7
            let cellY = y + 46 + CGFloat(row) * 46.7
            let wave = (1 + cos(CGFloat(column) * 0.83 - t * 2.20)) * 0.5
            let level = 0.45 + 0.52 * pow(wave, 1.6)
            let hue = blend(0x252525, tint, level)
            let housing = rounded(cellX - 3, cellY - 3, 36, 36, 8)
            let led = rounded(cellX, cellY, 30, 30, 6)
            fill(housing, 0x343434)
            fill(led, hue)
            stroke(led, tint, width: 1.05, alpha: 0.55 * level)
        }
    }
}

func mirrorAssembly(_ t: CGFloat) {
    canvas.saveGState()
    canvas.translateBy(x: 960, y: 520)
    canvas.scaleBy(x: 1.18, y: 1.18)
    canvas.translateBy(x: -960, y: -520)

    let v = Projection(center: point(960, 754))
    let contact = CGGradient(
        colorsSpace: colorSpace,
        colors: [color(0x252525, 0.24), color(0x252525, 0.12), color(0x252525, 0)] as CFArray,
        locations: [0, 0.55, 1]
    )!
    canvas.saveGState()
    canvas.translateBy(x: 938, y: 790)
    canvas.rotate(by: 0.11)
    canvas.scaleBy(x: 1, y: 0.155)
    canvas.drawRadialGradient(contact, startCenter: .zero, startRadius: 0,
                              endCenter: .zero, endRadius: 212, options: [])
    canvas.restoreGState()

    plinth(v, x: 176, z: 72, level: 0, thick: 27)
    shaft(v, height: 510)
    let ramp = clip(t - 2)
    let cycles = 0.22 * t + 0.37 * ramp * ramp + 0.74 * max(0, t - 3)
    let turn = 0.73 * cos(.pi * 2 * cycles)
    mirror(v, level: 55, w: 93, h: 124, angle: -0.46 + turn)
    mirror(v, level: 204, w: 93, h: 124, angle: 0.42 + turn)
    mirror(v, level: 353, w: 93, h: 124, angle: 0.04 + turn)
    canvas.restoreGState()
}

func scene(_ t: CGFloat, from: CGFloat, until: CGFloat, incoming: CGFloat, outgoing: CGFloat,
           draw: (CGFloat) -> Void) {
    let start = ease((t - from) / incoming)
    let end = 1 - ease((t - (until - outgoing)) / outgoing)
    guard start * end > 0 else { return }
    canvas.saveGState()
    canvas.setAlpha(start * end)
    canvas.beginTransparencyLayer(auxiliaryInfo: nil)
    draw(t - from)
    canvas.endTransparencyLayer()
    canvas.restoreGState()
}

func render(_ t: CGFloat) {
    let bounds = CGRect(x: 0, y: 0, width: 1920, height: 1080)
    if let matte = finish.matte {
        canvas.setFillColor(color(matte))
        canvas.fill(bounds)
    } else {
        canvas.clear(bounds)
    }

    scene(t, from: -0.12, until: 5.34, incoming: 0.50, outgoing: 0.22, draw: flow)
    if t < mirrorStart {
        scene(t, from: 5.27, until: mirrorStart + 0.21, incoming: 0.29, outgoing: 0.21, draw: ledMatrix)
    } else {
        mirrorAssembly(t - mirrorStart)
    }

    if t >= 0.42 && t < 5.24 {
        renderCaption(["I use Open-Meteo to get air quality", "and wind speed for Berkeley, California."])
    } else if t >= 5.55 && t < mirrorStart {
        renderCaption(["Higher PM2.5 shifts blue light to orange."])
    } else if t >= mirrorStart + 0.15 {
        renderCaption(["Stronger winds make the mirrors swing faster."])
    }
}

let start = sampleOnly ? sampleStart : 0
if args.count > 3 {
    let folder = URL(fileURLWithPath: args[3], isDirectory: true)
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    for time in args.dropFirst(4) {
        render(start + Double(time)!)
        let image = NSBitmapImageRep(cgImage: canvas.makeImage()!)
        let url = folder.appendingPathComponent("\(args[1])-\(time).png")
        try image.representation(using: .png, properties: [:])!.write(to: url)
    }
} else {
    let bytes = Data(bytesNoCopy: canvas.data!, count: outputWidth * outputHeight * 4, deallocator: .none)
    let frameCount = Int((sampleOnly ? sampleSeconds : seconds) * Double(fps))
    for frame in 0..<frameCount {
        autoreleasepool { render(start + Double(frame) / Double(fps)) }
        try FileHandle.standardOutput.write(contentsOf: bytes)
    }
}
