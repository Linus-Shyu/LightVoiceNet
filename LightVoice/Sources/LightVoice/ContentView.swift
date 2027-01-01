import SwiftUI

private let canvas = Color(red: 0.045, green: 0.055, blue: 0.078)
private let sidebar = Color(red: 0.065, green: 0.078, blue: 0.105)
private let card = Color(red: 0.105, green: 0.12, blue: 0.15)
private let subtle = Color(red: 0.58, green: 0.62, blue: 0.69)
private let accent = Color(red: 0.39, green: 0.69, blue: 1.0)

struct ContentView: View {
    @EnvironmentObject private var state: AppState
    @State private var section = 0
    var body: some View {
        HStack(spacing: 0) {
            navigation.frame(width: 220)
            Rectangle().fill(Color.white.opacity(0.06)).frame(width: 1)
            VStack(spacing: 0) {
                header
                ScrollView {
                    VStack(alignment: .leading, spacing: 20) {
                        if let error = state.errorMessage { errorBanner(error) }
                        summary
                        HStack(alignment: .top, spacing: 16) {
                            VStack(spacing: 16) { listeningCard; recognitionCard }
                                .frame(maxWidth: .infinity)
                            VStack(spacing: 16) { lampCard; modelCard }
                                .frame(width: 285)
                        }
                        activityCard
                        HStack(spacing: 6) {
                            Image(systemName: "lock.shield")
                            Text("Audio processed locally · No recordings saved")
                            Spacer()
                            Text("LightVoice  /  Local")
                        }.font(.system(size: 11)).foregroundStyle(subtle.opacity(0.8)).padding(.top, 2)
                    }.padding(.horizontal, 30).padding(.top, 24).padding(.bottom, 26)
                }
            }.background(canvas)
        }
        .preferredColorScheme(.dark)
        .background(canvas)
    }
    private var navigation: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 11) {
                ZStack {
                    RoundedRectangle(cornerRadius: 10).fill(LinearGradient(colors: [accent,Color(red:0.25,green:0.4,blue:0.86)],startPoint:.topLeading,endPoint:.bottomTrailing))
                    Image(systemName:"waveform").font(.system(size: 17, weight:.bold)).foregroundStyle(.white)
                }.frame(width:36,height:36)
                VStack(alignment:.leading,spacing:2) {
                    Text("LightVoice").font(.system(size:16,weight:.semibold))
                    Text("LOCAL CONTROL").font(.system(size:9,weight:.bold,design:.monospaced)).tracking(1.1).foregroundStyle(subtle)
                }
            }.padding(.top, 58).padding(.horizontal,20).padding(.bottom, 30)
            Text("WORKSPACE").font(.system(size:10,weight:.bold)).tracking(1.2).foregroundStyle(subtle.opacity(0.75)).padding(.horizontal,22).padding(.bottom,9)
            navItem("Dashboard", "square.grid.2x2.fill", selected:true)
            Spacer()
            HStack(spacing:9) {
                Circle().fill(state.ready ? Color.green : Color.orange).frame(width:7,height:7)
                VStack(alignment:.leading,spacing:3) {
                    Text(state.ready ? "Local service active" : "Connecting to local service") .font(.system(size:11,weight:.medium))
                    Text("macOS · Python backend").font(.system(size:10)).foregroundStyle(subtle)
                }
            }.padding(14).frame(maxWidth:.infinity,alignment:.leading)
                .background(Color.white.opacity(0.035),in:RoundedRectangle(cornerRadius:10)).padding(14)
        }.frame(maxHeight:.infinity).background(sidebar)
    }
    private func navItem(_ title:String,_ icon:String,selected:Bool) -> some View {
        HStack(spacing:11) {
            Image(systemName:icon).font(.system(size:13)).frame(width:16)
            Text(title).font(.system(size:13,weight:selected ? .semibold : .regular))
            Spacer()
        }.foregroundStyle(selected ? Color.white : subtle)
            .padding(.horizontal,13).padding(.vertical,10)
            .background(selected ? Color.white.opacity(0.085) : .clear,in:RoundedRectangle(cornerRadius:8))
            .padding(.horizontal,10)
    }
    private var header: some View {
        HStack {
            VStack(alignment:.leading,spacing:4) {
                Text("Dashboard").font(.system(size:21,weight:.bold))
                Text("Local voice and device status").font(.system(size:12)).foregroundStyle(subtle)
            }
            Spacer()
            HStack(spacing:6) {
                Circle().fill(state.ready ? Color.green : Color.orange).frame(width:6,height:6)
                Text(state.ready ? "LOCAL" : "Connecting").font(.system(size:11,weight:.semibold))
            }.foregroundStyle(state.ready ? Color.green : Color.orange)
                .padding(.horizontal,10).padding(.vertical,6).background(Color.white.opacity(0.05),in:Capsule())
        }.padding(.horizontal,30).padding(.top,29).padding(.bottom,20)
            .background(sidebar.opacity(0.55))
    }
    private var summary: some View {
        HStack(spacing: 0) {
            summaryItem("MICROPHONE", state.listening ? "Listening" : "Paused", state.listening ? "waveform" : "mic.slash", state.listening ? .green : subtle)
            separator
            summaryItem("RECOGNITION", "Local CNN", "cpu", accent)
            separator
            summaryItem("LAMP", state.lampState == "on" ? "On" : state.lampState == "off" ? "Off" : "Unknown", "lightbulb", state.lampState == "on" ? .yellow : subtle)
        }.padding(.vertical,17).panel()
    }
    private func summaryItem(_ caption:String,_ value:String,_ icon:String,_ tint:Color)->some View {
        HStack(spacing:11) {
            Image(systemName:icon).font(.system(size:16,weight:.medium)).foregroundStyle(tint).frame(width:34,height:34).background(tint.opacity(0.11),in:RoundedRectangle(cornerRadius:9))
            VStack(alignment:.leading,spacing:4) {
                Text(caption).font(.system(size:9,weight:.bold)).tracking(0.8).foregroundStyle(subtle)
                Text(value).font(.system(size:13,weight:.semibold)).lineLimit(1)
            }
            Spacer(minLength:0)
        }.frame(maxWidth:.infinity).padding(.horizontal,17)
    }
    private var separator: some View { Rectangle().fill(Color.white.opacity(0.07)).frame(width:1,height:32) }
    private var listeningCard: some View {
        VStack(alignment:.leading,spacing:18) {
            sectionHeader("Voice input", "MICROPHONE", "mic.fill")
            HStack(alignment:.center) {
                VStack(alignment:.leading,spacing:7) {
                    HStack(spacing:8) { Circle().fill(state.listening ? Color.green : subtle).frame(width:7,height:7); Text(state.listening ? "Listening" : "Listening paused").font(.system(size:16,weight:.semibold)) }
                    Text(state.listening ? "Say an on or off command" : "Start listening for local voice commands").font(.system(size:12)).foregroundStyle(subtle)
                }
                Spacer()
                Button(action:{state.listening ? state.stopListening() : state.startListening()}) {
                    Label(state.listening ? "Stop" : "Start listening",systemImage:state.listening ? "stop.fill" : "play.fill")
                        .font(.system(size:12,weight:.semibold)).frame(width:118).padding(.vertical,9)
                }.buttonStyle(.plain).foregroundStyle(state.listening ? .white : Color.black)
                    .background(state.listening ? Color.white.opacity(0.09) : accent,in:RoundedRectangle(cornerRadius:8))
                    .disabled(!state.ready)
            }
            HStack(spacing:10) {
                Image(systemName:"waveform").foregroundStyle(accent)
                GeometryReader { g in
                    ZStack(alignment:.leading) {
                        Capsule().fill(Color.white.opacity(0.07))
                        Capsule().fill(LinearGradient(colors:[accent,Color.cyan],startPoint:.leading,endPoint:.trailing)).frame(width:max(2,g.size.width * CGFloat(min(1,max(0,state.level)))))
                    }
                }.frame(height:5)
                Text(state.listening ? "LIVE" : "OFF").font(.system(size:9,weight:.bold,design:.monospaced)).foregroundStyle(state.listening ? Color.green : subtle)
            }
            HStack {
                Text("Input device").font(.system(size:11)).foregroundStyle(subtle)
                Spacer()
                Picker("Input device",selection:Binding(get: { state.selectedDevice }, set: { id in
                    guard let input = state.devices.first(where: { $0.id == id }) else { return }
                    UserDefaults.standard.set(input.name, forKey: "preferredInput")
                    state.selectedDevice = id
                })) {
                    if state.devices.isEmpty {Text("No microphone found").tag(-1)}
                    ForEach(state.devices) { device in Text(device.name).tag(device.id) }
                }.labelsHidden().frame(maxWidth:240).onChange(of:state.selectedDevice) { _ in if state.listening {state.startListening()} }
                Button {state.refreshDevices()} label:{Image(systemName:"arrow.clockwise")}.buttonStyle(.borderless).disabled(state.listening).help(state.listening ? "Stop listening to refresh devices" : "Refresh devices")
            }
        }.padding(18).panel()
    }
    private var recognitionCard: some View {
        VStack(alignment:.leading,spacing:16) {
            sectionHeader("Recognition", "RECOGNITION", "waveform.path")
            HStack(alignment:.firstTextBaseline,spacing:10) {
                Text(state.result == "ON" ? "Turn on" : state.result == "OFF" ? "Turn off" : state.result == "UNKNOWN" ? "Not recognized" : state.result)
                    .font(.system(size:26,weight:.bold))
                if state.score > 0 {Text("\(Int(state.score*100))%").font(.system(size:13,weight:.semibold,design:.monospaced)).foregroundStyle(accent)}
                Spacer()
                Text(state.result == "ON" ? "LIGHT ON" : state.result == "OFF" ? "LIGHT OFF" : "STANDBY").font(.system(size:10,weight:.bold,design:.monospaced)).tracking(0.8).foregroundStyle(subtle)
            }
            HStack(spacing:9) {
                scorePill("ON",0,.green); scorePill("OFF",1,accent); scorePill("OTHER",2,.orange)
            }
            Text("“Turn on the light”   /   “Turn off the light”")
                .font(.system(size:11)).foregroundStyle(subtle).lineLimit(1)
        }.padding(18).panel()
    }
    private func scorePill(_ label:String,_ i:Int,_ color:Color)->some View {
        HStack(spacing:6) {
            Circle().fill(color.opacity(0.9)).frame(width:5,height:5)
            Text(label).foregroundStyle(subtle)
            Spacer(minLength:2)
            Text("\(Int((state.probabilities.indices.contains(i) ? state.probabilities[i] : 0)*100))%").foregroundStyle(.white.opacity(0.85))
        }.font(.system(size:10,weight:.semibold,design:.monospaced)).padding(.horizontal,9).padding(.vertical,8)
            .background(Color.black.opacity(0.16),in:RoundedRectangle(cornerRadius:7))
    }
    private var lampCard: some View {
        VStack(alignment:.leading,spacing:16) {
            sectionHeader("Screen light", "DEVICE", "lightbulb.fill")
            HStack(spacing:12) {
                Image(systemName:state.lampState == "on" ? "lightbulb.fill" : "lightbulb")
                    .font(.system(size:22)).foregroundStyle(state.lampState == "on" ? .yellow : subtle)
                    .frame(width:46,height:46).background(Color.yellow.opacity(0.1),in:RoundedRectangle(cornerRadius:12))
                VStack(alignment:.leading,spacing:4) {
                    Text("Xiaomi Screen Light 1S").font(.system(size:12,weight:.semibold))
                    Text(state.lampMessage).font(.system(size:11)).foregroundStyle(subtle).lineLimit(2)
                }
            }
            HStack(spacing:8) {
                Button("Turn on") {state.lamp("ON")}.buttonStyle(DashboardButton())
                Button("Turn off") {state.lamp("OFF")}.buttonStyle(DashboardButton())
                Button {state.lamp("STATUS")} label:{Image(systemName:"arrow.clockwise").frame(width:22)}.buttonStyle(DashboardButton()).help("Refresh state")
            }.disabled(!state.ready)
            Rectangle().fill(Color.white.opacity(0.06)).frame(height:1)
            HStack(alignment:.center) {
                VStack(alignment:.leading,spacing:4) {
                    Text("Voice control").font(.system(size:12,weight:.semibold))
                    Text("Runs at score ≥ 70%").font(.system(size:10)).foregroundStyle(subtle)
                }
                Spacer()
                Toggle("Voice control",isOn:Binding(get:{state.control},set:{state.setControl($0)})).labelsHidden().toggleStyle(.switch).controlSize(.small).disabled(!state.ready)
            }
        }.padding(18).panel()
    }
    private var modelCard: some View {
        VStack(alignment:.leading,spacing:12) {
            sectionHeader("Model", "INFERENCE", "cpu")
            HStack {Text("CommandNet").font(.system(size:13,weight:.semibold));Spacer();Text("LOCAL").font(.system(size:9,weight:.bold,design:.monospaced)).foregroundStyle(.green)}
            Text("Local CNN · On-device inference").font(.system(size:11)).foregroundStyle(subtle)
            HStack {Text("Classes");Spacer();Text("ON  /  OFF  /  OTHER").foregroundStyle(.white.opacity(0.8))}.font(.system(size:10,design:.monospaced)).foregroundStyle(subtle)
        }.padding(18).panel()
    }
    private var activityCard: some View {
        VStack(alignment:.leading,spacing:14) {
            HStack {sectionHeader("Recent activity", "ACTIVITY", "clock.arrow.circlepath");Spacer();Text("Current session").font(.system(size:10)).foregroundStyle(subtle)}
            if state.events.isEmpty {
                HStack {Spacer();Text("Recognition activity will appear here").font(.system(size:12)).foregroundStyle(subtle);Spacer()}.padding(.vertical,16)
            } else {
                ForEach(Array(state.events.prefix(4))) { event in
                    HStack(spacing:10) {
                        Image(systemName:event.symbol).foregroundStyle(event.tint).frame(width:24,height:24).background(event.tint.opacity(0.1),in:RoundedRectangle(cornerRadius:6))
                        Text(event.title).font(.system(size:12,weight:.medium))
                        Text(event.detail).font(.system(size:11)).foregroundStyle(subtle)
                        Spacer()
                        Text(event.time,style:.time).font(.system(size:10,design:.monospaced)).foregroundStyle(subtle)
                    }
                }
            }
        }.padding(18).panel()
    }
    private func sectionHeader(_ title:String,_ caption:String,_ icon:String)->some View {
        HStack(spacing:8) {
            Image(systemName:icon).font(.system(size:11,weight:.semibold)).foregroundStyle(subtle)
            Text(title).font(.system(size:13,weight:.semibold))
            Spacer()
            Text(caption).font(.system(size:9,weight:.bold,design:.monospaced)).tracking(0.8).foregroundStyle(subtle.opacity(0.75))
        }
    }
    private func errorBanner(_ message:String)->some View {
        HStack {Image(systemName:"exclamationmark.triangle.fill");Text(message);Spacer();Button("Dismiss"){state.errorMessage=nil}.buttonStyle(.borderless)}
            .font(.system(size:12)).foregroundStyle(.orange).padding(12).background(Color.orange.opacity(0.1),in:RoundedRectangle(cornerRadius:9))
    }
}
private struct DashboardButton: ButtonStyle {
    func makeBody(configuration:Configuration)->some View {
        configuration.label.font(.system(size:11,weight:.semibold)).frame(maxWidth:.infinity).padding(.vertical,8)
            .background(Color.white.opacity(configuration.isPressed ? 0.14 : 0.07),in:RoundedRectangle(cornerRadius:7))
    }
}
private extension View {
    func panel()->some View {
        self.background(card,in:RoundedRectangle(cornerRadius:12))
            .overlay(RoundedRectangle(cornerRadius:12).stroke(Color.white.opacity(0.055),lineWidth:1))
    }
}
