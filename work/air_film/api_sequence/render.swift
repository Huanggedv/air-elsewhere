import AppKit
import CoreText

struct Recording: Decodable {
    let start: Double
    let samples: [[Double]]
}

struct Ink {
    let r: CGFloat
    let g: CGFloat
    let b: CGFloat

    init(_ hex: Int) {
        r = CGFloat((hex >> 16) & 255) / 255
        g = CGFloat((hex >> 8) & 255) / 255
        b = CGFloat(hex & 255) / 255
    }

    init(r: CGFloat, g: CGFloat, b: CGFloat) {
        self.r = r
        self.g = g
        self.b = b
    }

    func color(_ alpha: CGFloat = 1) -> CGColor {
        CGColor(srgbRed: r, green: g, blue: b, alpha: alpha)
    }

    func blend(with other: Ink, by amount: CGFloat) -> Ink {
        Ink(r: mix(r, other.r, amount), g: mix(g, other.g, amount), b: mix(b, other.b, amount))
    }
}

let args = CommandLine.arguments
let recording = try JSONDecoder().decode(Recording.self, from: Data(contentsOf: URL(fileURLWithPath: args[1])))
precondition(recording.samples.count == 96 && recording.samples.allSatisfy { $0.count == 2 })

let width = 3840
let height = 2160
let fps = 24
let duration = 14.0
let space = CGColorSpace(name: CGColorSpace.sRGB)!
let pixels = CGContext(
    data: nil, width: width, height: height, bitsPerComponent: 8, bytesPerRow: width * 4, space: space,
    bitmapInfo: CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
)!
pixels.translateBy(x: 0, y: CGFloat(height))
pixels.scaleBy(x: 2, y: -2)
pixels.setLineJoin(.round)
pixels.setLineCap(.round)

let fontURL = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Fonts/Repo.otf")
let typeface = CGFont(CGDataProvider(url: fontURL as CFURL)!)!
let regular = CTFontCreateWithGraphicsFont(typeface, 44, nil, nil)
precondition(CTFontCopyFamilyName(regular) as String == "Repo")
precondition(CTFontCopyName(regular, kCTFontStyleNameKey) as String? == "Regular")

let nearBlack = Ink(0x090A0D)
let paper = Ink(0xF0F1F5)
let gray = Ink(0xA8AEB9)
let dim = Ink(0x343A45)
let blue = Ink(0x709BFF)
let orange = Ink(0xFF8A54)
let windInk = Ink(0xABD8E4)
let shell = Ink(0x8996A9)
let firstHour = 46
let lastHour = 79
let minPM = recording.samples.map { $0[0] }.min()!
let maxPM = recording.samples.map { $0[0] }.max()!
let minWind = recording.samples.map { $0[1] }.min()!
let maxWind = recording.samples.map { $0[1] }.max()!
let dates = DateFormatter()
dates.locale = Locale(identifier: "en_US_POSIX")
dates.timeZone = TimeZone(identifier: "America/Los_Angeles")
dates.dateFormat = "MMM d  ·  HH:mm zzz"
let dateLabels = recording.samples.indices.map { hour in
    dates.string(from: Date(timeIntervalSince1970: recording.start + Double(hour) * 3600)).uppercased()
}

func p(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x, y: y) }
func clamp(_ t: CGFloat) -> CGFloat { min(1, max(0, t)) }
func mix(_ a: CGFloat, _ b: CGFloat, _ t: CGFloat) -> CGFloat { a + (b - a) * t }
func eased(_ t: CGFloat) -> CGFloat {
    let x = clamp(t)
    return x * x * (3 - 2 * x)
}
func fade(_ t: CGFloat, _ start: CGFloat, _ length: CGFloat) -> CGFloat { eased((t - start) / length) }

func replayIndex(at time: CGFloat) -> CGFloat {
    if time < 5.45 {
        return mix(CGFloat(firstHour), 54, clamp((time - 3.10) / 2.35))
    }
    if time < 8.90 {
        return mix(54, 71, (time - 5.45) / 3.45)
    }
    return mix(71, CGFloat(lastHour), clamp((time - 8.90) / 3.65))
}

func reading(_ channel: Int, at index: CGFloat) -> CGFloat {
    let hour = Int(index)
    return mix(recording.samples[hour][channel], recording.samples[min(lastHour, hour + 1)][channel],
               index - CGFloat(hour))
}

// Accumulate the mirrored sweep so a wind change changes its pace without snapping the shaft.
let sweepPhases: [CGFloat] = {
    var phase: CGFloat = 0
    return (0..<Int(duration * Double(fps))).map { frame in
        let t = CGFloat(frame) / CGFloat(fps)
        let wind = reading(1, at: replayIndex(at: t))
        let rate = mix(0.2, 0.82, clamp((wind - minWind) / (maxWind - minWind)))
        phase += rate * .pi * 2 * fade(t, 5.6, 1.0) / CGFloat(fps)
        return phase
    }
}()

func label(
    _ string: String, _ x: CGFloat, _ y: CGFloat, _ size: CGFloat, ink: Ink = paper,
    alpha: CGFloat = 1, tracking: CGFloat = 0, right: Bool = false
) {
    let font = CTFontCreateCopyWithAttributes(regular, size, nil, nil)
    let attributes: [NSAttributedString.Key: Any] = [
        NSAttributedString.Key(kCTFontAttributeName as String): font,
        NSAttributedString.Key(kCTForegroundColorAttributeName as String): ink.color(alpha),
        .kern: tracking
    ]
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: string, attributes: attributes))
    let box = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
    pixels.saveGState()
    pixels.translateBy(x: x, y: y)
    pixels.scaleBy(x: 1, y: -1)
    pixels.textMatrix = .identity
    pixels.textPosition = p(right ? -box.maxX : -box.minX, 0)
    CTLineDraw(line, pixels)
    pixels.restoreGState()
}

func path(_ points: [CGPoint], ink: Ink, alpha: CGFloat = 1, width: CGFloat = 1, fill: Ink? = nil) {
    guard let start = points.first else { return }
    pixels.beginPath()
    pixels.move(to: start)
    points.dropFirst().forEach { pixels.addLine(to: $0) }
    if let fill {
        pixels.closePath()
        pixels.setFillColor(fill.color(alpha))
    }
    pixels.setStrokeColor(ink.color(alpha))
    pixels.setLineWidth(width)
    pixels.drawPath(using: fill == nil ? .stroke : .fillStroke)
}

func dot(_ at: CGPoint, _ radius: CGFloat, ink: Ink, alpha: CGFloat = 1) {
    pixels.setFillColor(ink.color(alpha))
    pixels.fillEllipse(in: CGRect(x: at.x - radius, y: at.y - radius, width: radius * 2, height: radius * 2))
}

func halo(_ at: CGPoint, x radius: CGFloat, y verticalRadius: CGFloat, ink: Ink, alpha: CGFloat) {
    let gradient = CGGradient(colorsSpace: space, colors: [
        ink.color(alpha), ink.color(alpha * 0.34), ink.color(0)
    ] as CFArray, locations: [0, 0.5, 1])!
    pixels.saveGState()
    pixels.translateBy(x: at.x, y: at.y)
    pixels.scaleBy(x: 1, y: verticalRadius / radius)
    pixels.drawRadialGradient(gradient, startCenter: .zero, startRadius: 0, endCenter: .zero,
                              endRadius: radius, options: [])
    pixels.restoreGState()
}

func chartPoint(_ index: CGFloat, _ value: CGFloat, peak: CGFloat, y: CGFloat) -> CGPoint {
    p(mix(116, 822, (index - CGFloat(firstHour)) / CGFloat(lastHour - firstHour)), y + 82 * (1 - value / peak))
}

func renderReading(
    title: String, endpoint: String, unit: String, channel: Int, peak: CGFloat,
    baseline: CGFloat, index: CGFloat, value: CGFloat, ink: Ink, opacity: CGFloat
) {
    let shift = (1 - opacity) * 9
    let plotY = baseline + 62 + shift
    label(title, 116, baseline + shift, 43, alpha: opacity)
    label(endpoint, 116, baseline + 33 + shift, 23, ink: gray, alpha: opacity)
    label(String(format: "%.1f", Double(value)), 729, baseline + shift, 49, ink: ink, alpha: opacity, right: true)
    label(unit, 743, baseline + shift, 23, ink: gray, alpha: opacity)

    for grid in 0...2 {
        let y = plotY + CGFloat(grid) * 41
        path([p(116, y), p(822, y)], ink: dim, alpha: opacity * 0.68)
    }
    let points = (firstHour...lastHour).map { hour in
        chartPoint(CGFloat(hour), recording.samples[hour][channel], peak: peak, y: plotY)
    }
    path(points, ink: ink, alpha: opacity * 0.20, width: 1.65)
    let end = chartPoint(index, value, peak: peak, y: plotY)
    let count = Int(index) - firstHour + 1
    path(Array(points.prefix(count)) + [end], ink: ink, alpha: opacity, width: 2.6)
    path([p(end.x, plotY), p(end.x, plotY + 82)], ink: ink, alpha: opacity * 0.26)
    dot(end, 4.2, ink: ink, alpha: opacity)
}

func box(_ x: CGFloat, _ y: CGFloat, _ z: CGFloat) -> CGPoint {
    p(1130 + x + 0.59 * z, 878 - y - 0.36 * z + 0.135 * x)
}

func cuboid(
    x: CGFloat, y: CGFloat, z: CGFloat, w: CGFloat, h: CGFloat, d: CGFloat,
    ink: Ink, face: Ink, side: Ink, top: Ink, width: CGFloat = 1.35
) {
    let a = box(x, y, z), b = box(x + w, y, z), c = box(x + w, y, z + d)
    let e = box(x, y + h, z), f = box(x + w, y + h, z), g = box(x + w, y + h, z + d)
    let h = box(x, y + h, z + d)
    path([b, c, g, f], ink: ink, width: width, fill: side)
    path([a, b, f, e], ink: ink, width: width, fill: face)
    path([e, f, g, h], ink: ink, width: width, fill: top)
}

func mirror(_ height: CGFloat, _ angle: CGFloat, _ tint: Ink) {
    func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint {
        box(155 + cos(angle) * x, height + y, 102 + sin(angle) * x)
    }
    let shape = [point(-54, 0), point(54, 0), point(54, 66), point(-54, 66)]
    path(shape, ink: Ink(0xC8D4E4), width: 1.65, fill: Ink(0x19222E))
    path([point(-48, 5), point(48, 5), point(48, 61), point(-48, 61), point(-48, 5)],
         ink: tint, alpha: 0.64, width: 1.3)
    path([point(-44, 14), point(14, 61)], ink: Ink(0xD5E0EF), alpha: 0.16)
}

func drawDevice(t: CGFloat, tint: Ink, phase: CGFloat, power: CGFloat, reflections: CGFloat) {
    let up = fade(t, 0.38, 1.45)
    pixels.saveGState()
    pixels.setAlpha(up)
    pixels.translateBy(x: 0, y: 14 * (1 - up))
    let plate = Ink(0x151922)
    let edge = Ink(0x718295)
    let dark = Ink(0x10141B)
    let roof = Ink(0x1E2632)
    let left = box(0, 62, 0), right = box(455, 62, 0)
    let far = box(455, 62, 201), back = box(0, 62, 201)
    let topLeft = box(0, 346, 0), topRight = box(455, 346, 0)
    let topFar = box(455, 346, 201), topBack = box(0, 346, 201)
    path([topBack, back, far, topFar], ink: edge, alpha: 0.36)
    path([topBack, topFar], ink: edge, alpha: 0.29)
    cuboid(x: 0, y: 0, z: 0, w: 455, h: 62, d: 201,
           ink: edge, face: dark, side: Ink(0x0D1119), top: plate)

    if power > 0 {
        halo(box(131, 69, 94), x: 237, y: 107, ink: tint, alpha: power * 0.30)
        halo(box(156, 143, 102), x: 158, y: 176, ink: tint, alpha: power * 0.095)
    }
    for row in 0..<8 {
        for column in 0..<8 {
            let x = 54 + CGFloat(column) * 19
            let z = 25 + CGFloat(row) * 19
            let wave = 0.5 + 0.5 * cos(CGFloat(column) * 0.79 - t * 2.3)
            let lit = plate.blend(with: tint, by: power * (0.38 + 0.52 * wave))
            path([box(x, 64, z), box(x + 11, 64, z), box(x + 11, 64, z + 11), box(x, 64, z + 11)],
                 ink: lit, width: 0.65, fill: lit)
        }
    }

    cuboid(x: 295, y: 62, z: 81, w: 126, h: 125, d: 85,
           ink: Ink(0x566375), face: dark, side: Ink(0x0C1119), top: plate)
    for z in [CGFloat(96), 133] {
        path([box(313, 187, z), box(404, 187, z), box(404, 187, z + 16), box(313, 187, z + 16)],
             ink: Ink(0x566375), width: 0.9, fill: nearBlack)
    }
    path([box(155, 67, 102), box(155, 350, 102)], ink: shell, alpha: 0.65, width: 2)
    let turn = 0.46 * sin(phase)
    for (level, angle) in [(CGFloat(102), -0.88), (177, 0.39), (252, -0.33)] {
        mirror(level, angle + turn, tint)
    }
    for (index, endX) in [CGFloat(63), 214, 278].enumerated() {
        let reflection = box(endX + 29 * sin(phase + CGFloat(index) * 0.32), 67, 32 + CGFloat(index) * 37)
        let center = box(155, 137 + CGFloat(index) * 73, 102)
        path([center, reflection], ink: gray, alpha: reflections * 0.10, width: 4)
        path([center, reflection], ink: paper, alpha: reflections * 0.47, width: 1.3)
    }
    path([topLeft, left, right, topRight], ink: shell, alpha: 0.69, width: 1.55)
    path([right, far, topFar], ink: shell, alpha: 0.67, width: 1.55)
    path([box(455, 62, 6), box(455, 346, 6)], ink: shell, alpha: 0.25)
    path([box(5, 63, 1), box(5, 343, 1)], ink: shell, alpha: 0.20)
    cuboid(x: -5, y: 346, z: -2, w: 465, h: 13, d: 205,
           ink: edge, face: dark, side: dark, top: roof)
    cuboid(x: 129, y: 359, z: 83, w: 59, h: 37, d: 38,
           ink: windInk, face: plate, side: dark, top: roof)
    for (x, z) in [(CGFloat(43), CGFloat(49)), (78, 145), (360, 134)] {
        path([box(x, 359, z), box(x + 39, 359, z), box(x + 39, 402, z), box(x + 21, 402, z)],
             ink: edge, width: 1.25, fill: plate)
    }
    pixels.restoreGState()
}

func hook(_ points: [CGPoint], ink: Ink, alpha: CGFloat, t: CGFloat) {
    path(points, ink: ink, alpha: alpha * 0.52, width: 1.35)
    guard let start = points.first, let end = points.last else { return }
    let tick = (t * 0.8).truncatingRemainder(dividingBy: 1)
    dot(end, 3.8, ink: ink, alpha: alpha)
    let onWire = p(mix(start.x, points[1].x, tick), mix(start.y, points[1].y, tick))
    dot(onWire, 2.6, ink: ink, alpha: alpha * sin(.pi * tick))
}

func render(_ t: CGFloat) {
    pixels.setFillColor(nearBlack.color())
    pixels.fill(CGRect(x: 0, y: 0, width: 1920, height: 1080))

    let heading = fade(t, -0.04, 0.69)
    label("BERKELEY, CALIFORNIA", 116, 131 + 8 * (1 - heading), 25, ink: gray, alpha: heading, tracking: 4)
    label("Open-Meteo API", 116, 235 + 14 * (1 - heading), 88, alpha: heading)
    label("37.8716° N   /   122.2727° W", 119, 293, 24, ink: gray, alpha: fade(t, 0.55, 0.7), tracking: 1)
    path([p(116, 333), p(mix(116, 1798, fade(t, 0.65, 0.95)), 333)], ink: dim, width: 1.25)

    let index = replayIndex(at: t)
    let hour = Int(index)
    let air = reading(0, at: index)
    let wind = reading(1, at: index)
    let tint = blue.blend(with: orange, by: eased((air - minPM) / (maxPM - minPM)))
    let a = fade(t, 1.15, 0.76)
    let w = fade(t, 2.03, 0.77)
    renderReading(title: "PM2.5", endpoint: "GET /v1/air-quality", unit: "µg/m³", channel: 0,
                  peak: 40, baseline: 432, index: index, value: air, ink: tint, opacity: a)
    renderReading(title: "Wind speed at 10 m", endpoint: "GET /v1/forecast", unit: "km/h", channel: 1,
                  peak: 15, baseline: 686, index: index, value: wind, ink: windInk, opacity: w)

    let ledOn = fade(t, 5.12, 0.92)
    let servoOn = fade(t, 8.98, 0.8)
    let phase = sweepPhases[min(sweepPhases.count - 1, Int(t * CGFloat(fps)))]
    drawDevice(t: t, tint: tint, phase: phase, power: ledOn, reflections: servoOn)
    let ledTag = p(1140, 951)
    let servoTag = p(1692, 384)
    let ledTarget = box(123, 64, 32)
    let servoTarget = box(163, 395, 104)
    label("PM2.5  →  LED color", ledTag.x, ledTag.y, 29, alpha: ledOn)
    hook([p(ledTag.x + 302, 941), p(1491, 941), p(1491, 892), ledTarget], ink: tint, alpha: ledOn, t: t)
    label("Wind speed  →  Mirror speed", servoTag.x, servoTag.y, 29, alpha: servoOn, right: true)
    hook([p(1292, 374), p(1249, 374), p(1249, 409), servoTarget], ink: windInk, alpha: servoOn, t: t)

    let endpoints = fade(t, 2.3, 0.9)
    path([p(848, 432), p(888, 432), p(888, 555), p(916, 555)], ink: tint, alpha: endpoints * 0.46, width: 1.3)
    path([p(848, 686), p(888, 686), p(888, 555)], ink: windInk, alpha: endpoints * 0.46, width: 1.3)
    path([p(995, 555), p(1089, 555)], ink: gray, alpha: endpoints * 0.5, width: 1.3)
    path([p(1081, 550), p(1089, 555), p(1081, 560)], ink: gray, alpha: endpoints * 0.55, width: 1.3)
    label("ESP32", 926, 563, 23, ink: gray, alpha: endpoints)
    let trace = (t * 0.81).truncatingRemainder(dividingBy: 1)
    dot(p(mix(998, 1087, trace), 555), 2.8, ink: paper, alpha: endpoints * sin(.pi * trace))

    let footer = fade(t, 2.6, 0.85)
    label("HOURLY REPLAY   /   " + dateLabels[hour], 116, 912, 20, ink: gray, alpha: footer, tracking: 2.4)
    label("Modeled data: Open-Meteo · Air quality: Copernicus CAMS", 116, 1005, 19, ink: gray, alpha: footer * 0.85)
}

if args.count > 2 {
    let folder = URL(fileURLWithPath: args[2], isDirectory: true)
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    for time in args.dropFirst(3) {
        render(Double(time)!)
        let image = NSBitmapImageRep(cgImage: pixels.makeImage()!)
        try image.representation(using: .png, properties: [:])!.write(to: folder.appendingPathComponent("api-\(time).png"))
    }
} else {
    let sample = Data(bytesNoCopy: pixels.data!, count: width * height * 4, deallocator: .none)
    for frame in 0..<Int(duration * Double(fps)) {
        autoreleasepool { render(Double(frame) / Double(fps)) }
        try FileHandle.standardOutput.write(contentsOf: sample)
    }
}
