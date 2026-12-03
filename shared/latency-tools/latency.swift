// Records the mic and launches beeps (afplay -> default output = AirPlay "Multiroom"), all timed on mach host time.
// Usage: swift latency.swift <beep.wav> <out-prefix> <gap1> <gap2> ...   (gaps in seconds before each beep)
import AVFoundation
import Foundation

let args = CommandLine.arguments
let beep = args[1], prefix = args[2]
let gaps = args.dropFirst(3).compactMap { Double($0) }

var tb = mach_timebase_info_data_t(); mach_timebase_info(&tb)
func secs(_ host: UInt64) -> Double { Double(host) * Double(tb.numer) / Double(tb.denom) / 1e9 }

let engine = AVAudioEngine()
let input = engine.inputNode
let fmt = input.outputFormat(forBus: 0)
let lock = NSLock()
var samples = [Float]()
var firstHost: UInt64 = 0
input.installTap(onBus: 0, bufferSize: 1024, format: fmt) { buf, when in
    lock.lock(); defer { lock.unlock() }
    if firstHost == 0 && when.isHostTimeValid { firstHost = when.hostTime }
    let p = buf.floatChannelData![0]
    samples.append(contentsOf: UnsafeBufferPointer(start: p, count: Int(buf.frameLength)))
}
try engine.start()
Thread.sleep(forTimeInterval: 1.5)

var sent = [Double]()
for g in gaps {
    Thread.sleep(forTimeInterval: g)
    let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/bin/afplay"); p.arguments = [beep]
    sent.append(secs(mach_absolute_time()))
    try p.run()
}
Thread.sleep(forTimeInterval: 4.0)
engine.stop()

lock.lock()
let data = samples.withUnsafeBufferPointer { Data(buffer: $0) }
try data.write(to: URL(fileURLWithPath: prefix + ".f32"))
let meta = "rate \(fmt.sampleRate)\nfirst \(secs(firstHost))\n" + sent.map { "sent \($0)" }.joined(separator: "\n") + "\n"
try meta.write(toFile: prefix + ".txt", atomically: true, encoding: .utf8)
print("recorded \(samples.count) samples @ \(fmt.sampleRate) Hz, \(sent.count) beeps")
lock.unlock()
