// HubSoft Engine • GPL-3.0-only. Local guidance for iPhone, including models without an Island.
import AVKit
import AVFoundation
import SwiftUI
import CoreMedia
import CoreVideo

enum HorizonDestination {
    case developer, management, tunnel

    var links: [String] {
        switch self {
        case .developer:
            return ["settings-navigation://com.apple.Settings.PrivacyAndSecurity/DEVELOPER_MODE",
                    "settings-navigation://com.apple.Settings.PrivacyAndSecurity"]
        case .management:
            return ["settings-navigation://com.apple.Settings.General/ManagedConfigurationList",
                    "prefs:root=General&path=ManagedConfigurationList"]
        case .tunnel: return ["clashmi://"]
        }
    }

    // These iOS routes are best effort. Never substitute the Settings page of our own app.
    @MainActor func open() async -> Bool {
        for link in links {
            guard UIApplication.shared.applicationState == .active else { return false }
            if let url = URL(string: link), await UIApplication.shared.open(url) { return true }
        }
        return false
    }
}

// One layer carries both the instructions and the live PIN. No file, network, clipboard or screen capture.
final class HorizonGuideSurface: UIView {
    override class var layerClass: AnyClass { AVSampleBufferDisplayLayer.self }
    var display: AVSampleBufferDisplayLayer { layer as! AVSampleBufferDisplayLayer }
}

struct HorizonGuidePreview: UIViewRepresentable {
    let guide: HorizonGuide
    func makeUIView(context: Context) -> HorizonGuideSurface {
        let surface = HorizonGuideSurface()
        surface.backgroundColor = UIColor.black
        surface.layer.cornerRadius = 14
        surface.clipsToBounds = true
        surface.display.videoGravity = .resizeAspect
        guide.attach(surface.display)
        return surface
    }
    func updateUIView(_ uiView: HorizonGuideSurface, context: Context) {}
}

private final class GuidePlayback: NSObject, AVPictureInPictureSampleBufferPlaybackDelegate {
    func pictureInPictureController(_ controller: AVPictureInPictureController, setPlaying playing: Bool) {}
    func pictureInPictureControllerTimeRangeForPlayback(_ controller: AVPictureInPictureController) -> CMTimeRange {
        CMTimeRange(start: .negativeInfinity, duration: .positiveInfinity)
    }
    func pictureInPictureControllerIsPlaybackPaused(_ controller: AVPictureInPictureController) -> Bool { false }
    func pictureInPictureController(_ controller: AVPictureInPictureController, didTransitionToRenderSize size: CMVideoDimensions) {}
    func pictureInPictureController(_ controller: AVPictureInPictureController, skipByInterval interval: CMTime, completion completionHandler: @escaping @Sendable () -> Void) { completionHandler() }
}

@MainActor
final class HorizonGuide: NSObject, ObservableObject, AVPictureInPictureControllerDelegate {
    struct Frame: Equatable {
        let label: String
        let heading: String
        let detail: String
        var pin = false
        static let pairing = Frame(label: "PRIVACY E SICUREZZA", heading: "Modalità sviluppatore", detail: "Tocca «Abbina con Atelier»")
        static let trust = Frame(label: "GENERALI  /  VPN E GESTIONE DISPOSITIVO", heading: "Tocca il tuo account", detail: "Poi scegli «Autorizza»")
        static let tunnel = Frame(label: "CONNESSIONE  /  WI-FI", heading: "Apri Clash Mi", detail: "Seleziona Loopback, connetti e torna in Engine")
    }

    @Published private(set) var warning = ""
    @Published private(set) var floating = false
    private var frame = Frame.pairing
    private var controller: AVPictureInPictureController?
    private weak var layer: AVSampleBufferDisplayLayer?
    private let playback = GuidePlayback()
    private var ticker: Task<Void, Never>?
    private var navigation: Task<Void, Never>?
    private var armed = false
    private var wantsPiP = false
    private var startedAudio = false

    func attach(_ layer: AVSampleBufferDisplayLayer) {
        self.layer = layer
        if AVPictureInPictureController.isPictureInPictureSupported() {
            let source = AVPictureInPictureController.ContentSource(sampleBufferDisplayLayer: layer, playbackDelegate: playback)
            controller = AVPictureInPictureController(contentSource: source)
            controller?.requiresLinearPlayback = true
            controller?.delegate = self
        }
        draw()
    }

    func display(_ next: Frame) {
        if next == frame { return }
        if frame.pin { layer?.flushAndRemoveImage() }
        frame = next
        draw()
    }

    func beginPairing() {
        let pairing = PhonePairing.shared
        guard PhonePairing.isSupported, !pairing.isActive else { return }
        pairing.guide = self
        armed = true
        pairing.start()
        start()
    }

    // Invoked directly by PhonePairing, even when SwiftUI isn't refreshing behind Settings.
    func changed(_ status: PhonePairing.Status) {
        switch status {
        case .starting:
            display(.init(label: "ACCESSO ALLA RETE LOCALE", heading: "Tocca «Consenti»", detail: "Poi attendi qualche secondo"))
        case .ready:
            display(.pairing)
            if armed {
                armed = false
                open(.developer)
            }
        case .enterCode(let code):
            armed = false
            display(.init(label: "CODICE ATELIER", heading: code, detail: "Digita queste 6 cifre", pin: true))
        case .paired:
            armed = false
            navigation?.cancel()
            display(.init(label: "HORIZON  /  ATELIER", heading: "iPhone abbinato", detail: "Torna in Engine per verificare la connessione"))
        case .idle, .failed:
            finish()
        }
    }

    func start() {
        warning = ""
        guard let controller else {
            warning = "PiP non disponibile. Segui il riquadro qui in Engine."
            return
        }
        if controller.isPictureInPictureActive || wantsPiP { return }
        if !SilentAudio.shared.isPlaying {
            do {
                let audio = AVAudioSession.sharedInstance()
                try audio.setCategory(.playback, mode: .moviePlayback, options: [.mixWithOthers])
                try audio.setActive(true)
                startedAudio = true
            } catch {
                warning = "Avvio della guida audio/video non riuscito. Riprova o segui le istruzioni qui."
            }
        }
        wantsPiP = true
        ticker?.cancel()
        draw()
        let requested = controller.isPictureInPicturePossible && UIApplication.shared.applicationState == .active
        if requested { controller.startPictureInPicture() }
        ticker = Task { [weak self] in
            var asked = requested
            var attempts = 0
            while !Task.isCancelled {
                try? await Task.sleep(for: .milliseconds(200))
                guard !Task.isCancelled, let self, self.wantsPiP else { return }
                self.draw()
                if self.floating || UIApplication.shared.applicationState == .inactive { continue }
                attempts += 1
                if !asked, controller.isPictureInPicturePossible, UIApplication.shared.applicationState == .active {
                    asked = true
                    controller.startPictureInPicture()
                }
                if attempts > 20 {
                    self.unavailable()
                    return
                }
            }
        }
    }

    func open(_ target: HorizonDestination) {
        navigation?.cancel()
        start()
        navigation = Task { [weak self] in
            // Wait for Local Network permission to close and for the PiP to actually start.
            for _ in 0..<120 {
                guard !Task.isCancelled, let self else { return }
                if UIApplication.shared.applicationState == .active && (self.floating || !self.wantsPiP) { break }
                try? await Task.sleep(for: .milliseconds(100))
            }
            guard !Task.isCancelled, let self, UIApplication.shared.applicationState == .active else { return }
            if !(await target.open()), !Task.isCancelled {
                self.warning = "iOS non ha aperto la schermata. Segui il percorso indicato nel riquadro."
            }
        }
    }

    private func unavailable() {
        stopPlayer()
        warning = "Riquadro non disponibile. Segui le istruzioni qui e torna in Engine per leggere il codice."
    }

    private func stopPlayer() {
        wantsPiP = false
        ticker?.cancel()
        ticker = nil
        floating = false
        if startedAudio && !SilentAudio.shared.isPlaying {
            try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
        }
        startedAudio = false
    }

    func finish() {
        navigation?.cancel()
        armed = false
        if PhonePairing.shared.guide === self { PhonePairing.shared.guide = nil }
        display(.pairing)
        if controller?.isPictureInPictureActive == true { controller?.stopPictureInPicture() }
        stopPlayer()
    }

    nonisolated func pictureInPictureControllerDidStartPictureInPicture(_ controller: AVPictureInPictureController) {
        Task { @MainActor [weak self, weak controller] in
            guard let self, let controller, self.controller === controller else { return }
            guard self.wantsPiP else { controller.stopPictureInPicture(); return }
            self.floating = true
            self.warning = ""
        }
    }
    nonisolated func pictureInPictureControllerDidStopPictureInPicture(_ controller: AVPictureInPictureController) {
        Task { @MainActor [weak self, weak controller] in
            guard let self, let controller, self.controller === controller else { return }
            self.stopPlayer()
        }
    }
    nonisolated func pictureInPictureController(_ controller: AVPictureInPictureController, failedToStartPictureInPictureWithError error: Error) {
        Task { @MainActor [weak self, weak controller] in
            guard let self, let controller, self.controller === controller else { return }
            self.unavailable()
        }
    }

    private func draw() {
        guard let layer else { return }
        if layer.status == .failed { layer.flush() }
        guard layer.isReadyForMoreMediaData else { return }
        let w = 800, h = 450
        var pixel: CVPixelBuffer?
        let attrs = [kCVPixelBufferIOSurfacePropertiesKey as String: [:] as NSDictionary] as CFDictionary
        guard CVPixelBufferCreate(nil, w, h, kCVPixelFormatType_32BGRA, attrs, &pixel) == kCVReturnSuccess, let pixel else { return }
        CVPixelBufferLockBaseAddress(pixel, [])
        do {
            defer { CVPixelBufferUnlockBaseAddress(pixel, []) }
            let flags = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
            guard let c = CGContext(data: CVPixelBufferGetBaseAddress(pixel), width: w, height: h,
                                    bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(pixel),
                                    space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: flags) else { return }
            c.translateBy(x: 0, y: CGFloat(h))
            c.scaleBy(x: 1, y: -1)
            UIGraphicsPushContext(c)
            defer { UIGraphicsPopContext() }
            c.setFillColor(UIColor(red: 0.035, green: 0.09, blue: 0.17, alpha: 1).cgColor)
            c.fill(CGRect(x: 0, y: 0, width: w, height: h))
            let accent = UIColor(red: 0.44, green: 0.86, blue: 1, alpha: 1)
            func text(_ string: String, _ size: CGFloat, _ top: CGFloat, _ height: CGFloat, _ color: UIColor, digits: Bool = false) {
                let style = NSMutableParagraphStyle()
                style.alignment = .center
                style.lineBreakMode = .byWordWrapping
                var font = digits ? UIFont.monospacedDigitSystemFont(ofSize: size, weight: .bold) : UIFont.systemFont(ofSize: size, weight: .bold)
                let rect = CGRect(x: 26, y: top, width: 748, height: height)
                let options: NSStringDrawingOptions = [.usesLineFragmentOrigin, .usesFontLeading]
                var attributes: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: color, .paragraphStyle: style]
                while string.boundingRect(with: CGSize(width: rect.width, height: 1000), options: options, attributes: attributes, context: nil).height > height && font.pointSize > 24 {
                    font = font.withSize(font.pointSize - 2)
                    attributes[.font] = font
                }
                (string as NSString).draw(with: rect, options: options, attributes: attributes, context: nil)
            }
            text(frame.label, 37, 32, 60, accent)
            text(frame.heading, frame.pin ? 128 : 64, 106, 158, .white, digits: frame.pin)
            text(frame.detail, 44, 282, 130, .white)
        }
        var format: CMVideoFormatDescription?
        guard CMVideoFormatDescriptionCreateForImageBuffer(allocator: nil, imageBuffer: pixel, formatDescriptionOut: &format) == noErr, let format else { return }
        var timing = CMSampleTimingInfo(duration: CMTime(value: 1, timescale: 5), presentationTimeStamp: CMClockGetTime(CMClockGetHostTimeClock()), decodeTimeStamp: .invalid)
        var sample: CMSampleBuffer?
        guard CMSampleBufferCreateReadyWithImageBuffer(allocator: nil, imageBuffer: pixel, formatDescription: format, sampleTiming: &timing, sampleBufferOut: &sample) == noErr, let sample else { return }
        if let attachments = CMSampleBufferGetSampleAttachmentsArray(sample, createIfNecessary: true) as? [NSMutableDictionary] {
            attachments.first?[kCMSampleAttachmentKey_DisplayImmediately as String] = true
        }
        layer.enqueue(sample)
    }
}
