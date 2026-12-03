// Lists AirPlay receivers on the Mac's AirPlay audio device and selects one (data source), making it default output.
// Usage: swift airplay.swift [receiver-name]
import CoreAudio
import Foundation

func prop<T>(_ obj: AudioObjectID, _ sel: AudioObjectPropertySelector, _ v: inout T, _ scope: AudioObjectPropertyScope = kAudioObjectPropertyScopeGlobal) -> OSStatus {
    var addr = AudioObjectPropertyAddress(mSelector: sel, mScope: scope, mElement: kAudioObjectPropertyElementMain)
    var size = UInt32(MemoryLayout<T>.size)
    return AudioObjectGetPropertyData(obj, &addr, 0, nil, &size, &v)
}

var addr = AudioObjectPropertyAddress(mSelector: kAudioHardwarePropertyDevices, mScope: kAudioObjectPropertyScopeGlobal, mElement: kAudioObjectPropertyElementMain)
var size: UInt32 = 0
AudioObjectGetPropertyDataSize(AudioObjectID(kAudioObjectSystemObject), &addr, 0, nil, &size)
var ids = [AudioObjectID](repeating: 0, count: Int(size) / MemoryLayout<AudioObjectID>.size)
AudioObjectGetPropertyData(AudioObjectID(kAudioObjectSystemObject), &addr, 0, nil, &size, &ids)

guard let dev = ids.first(where: { var t: UInt32 = 0; _ = prop($0, kAudioDevicePropertyTransportType, &t); return t == kAudioDeviceTransportTypeAirPlay }) else {
    print("no AirPlay device"); exit(1)
}
let out = kAudioDevicePropertyScopeOutput
var sa = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyDataSources, mScope: out, mElement: kAudioObjectPropertyElementMain)
AudioObjectGetPropertyDataSize(dev, &sa, 0, nil, &size)
var sources = [UInt32](repeating: 0, count: Int(size) / 4)
AudioObjectGetPropertyData(dev, &sa, 0, nil, &size, &sources)

func name(_ src: UInt32) -> String {
    var s = src; var cf: Unmanaged<CFString>?
    var tr = AudioValueTranslation(mInputData: &s, mInputDataSize: 4, mOutputData: &cf, mOutputDataSize: UInt32(MemoryLayout<Unmanaged<CFString>?>.size))
    var a = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyDataSourceNameForIDCFString, mScope: kAudioDevicePropertyScopeOutput, mElement: kAudioObjectPropertyElementMain)
    var sz = UInt32(MemoryLayout<AudioValueTranslation>.size)
    AudioObjectGetPropertyData(dev, &a, 0, nil, &sz, &tr)
    return cf?.takeRetainedValue() as String? ?? "?"
}
var cur: UInt32 = 0; _ = prop(dev, kAudioDevicePropertyDataSource, &cur, out)
print("receivers:", sources.map { name($0) + ($0 == cur ? " (selected)" : "") }.joined(separator: ", "))

if CommandLine.arguments.count > 1, let want = sources.first(where: { name($0) == CommandLine.arguments[1] }) {
    var v = want
    var a = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyDataSource, mScope: out, mElement: kAudioObjectPropertyElementMain)
    print("set data source:", AudioObjectSetPropertyData(dev, &a, 0, nil, 4, &v))
    var d = dev
    var da = AudioObjectPropertyAddress(mSelector: kAudioHardwarePropertyDefaultOutputDevice, mScope: kAudioObjectPropertyScopeGlobal, mElement: kAudioObjectPropertyElementMain)
    print("set default output:", AudioObjectSetPropertyData(AudioObjectID(kAudioObjectSystemObject), &da, 0, nil, 4, &d))
    _ = prop(dev, kAudioDevicePropertyDataSource, &cur, out); print("now selected:", name(cur))
}
