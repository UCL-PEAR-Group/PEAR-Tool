pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: player
    required property var studio
    required property var phases
    required property var point
    required property var record
    readonly property real duration: record.fine.cycle_s
    readonly property real fraction: (point.t || 0)/duration
    readonly property real speed: [0.25,0.5,1,2][speedBox.currentIndex]
    property bool playing: false
    property real offset: 0
    property real started: 0
    color: "#FFFFFF"; border.color: "#D4E1E7"; radius: 9
    implicitHeight: 64
    onVisibleChanged: if (!visible) playing = false
    function stop() { playing=false }
    function toggle() {
        if (playing) { stop(); return }
        if (fraction>=1) studio.select(0)
        offset=fraction; started=Date.now(); playing=true
    }
    function step(n) { stop(); studio.select(point.index+n) }
    function skip(forward) {
        stop()
        const end=record.chart.count-1
        const indices = phases.map(p => p.start).concat([end])
        const go = forward ? indices.find(i => i>point.index) : indices.reverse().find(i => i<point.index)
        studio.select(go ?? (forward ? end : 0))
    }
    Timer {
        interval: 20; repeat: true; running: player.playing
        onTriggered: {
            const f=player.offset+(Date.now()-player.started)*player.speed/(player.duration*1000)
            player.studio.seek(loop.checked ? f%1 : Math.min(1,f))
            if (f>=1 && !loop.checked) player.stop()
        }
    }
    Shortcut { enabled: player.visible; sequence: "Left"; onActivated: player.step(-1) }
    Shortcut { enabled: player.visible; sequence: "Right"; onActivated: player.step(1) }
    Shortcut { enabled: player.visible; sequence: "Home"; onActivated: player.step(-player.record.chart.count) }
    Shortcut { enabled: player.visible; sequence: "End"; onActivated: player.step(player.record.chart.count) }

    component Transport: Button {
        id: key
        required property string glyph
        required property string title
        property bool main: false
        property bool flip: false
        implicitWidth: main ? 37 : 27; implicitHeight: main ? 37 : 30
        Accessible.name: title
        ToolTip.visible: hovered; ToolTip.text: title; ToolTip.delay: 500
        contentItem: Item {
            Glyph {
                anchors.centerIn: parent; name: key.glyph
                ink: key.main ? "#FFFFFF" : key.checked ? "#00786D" : "#32566D"
                width: key.main ? 20 : 18; height: width; rotation: key.flip ? 180 : 0
            }
        }
        background: Rectangle {
            radius: key.main ? 20 : 5
            color: key.main ? (key.hovered ? "#005E58" : "#007D72") : key.checked || key.hovered ? "#E0F3F1" : "transparent"
            border.color: key.visualFocus ? "#309E99" : "transparent"
        }
    }
    RowLayout {
        anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; spacing: 7
        Transport {
            objectName: "play"; main: true; glyph: player.playing ? "pause" : "play"
            title: player.playing ? "Pause playback" : "Play cycle"
            onClicked: player.toggle()
        }
        Transport { objectName: "previous"; glyph: "step"; title: "Previous phase"; flip: true; onClicked: player.skip(false) }
        Transport { objectName: "next"; glyph: "step"; title: "Next phase"; onClicked: player.skip(true) }
        Item {
            id: track
            Layout.fillWidth: true; Layout.preferredHeight: 40; Layout.leftMargin: 9; Layout.rightMargin: 13
            Repeater {
                model: player.phases
                Item {
                    required property var modelData
                    x: modelData.lo*track.width; width: (modelData.hi-modelData.lo)*track.width
                    height: track.height
                    Label {
                        width: parent.width; horizontalAlignment: Text.AlignHCenter
                        text: parent.modelData.name
                        font.pixelSize: track.width<440 ? 11 : 12
                        font.weight: player.point.phase===text ? Font.Bold : Font.Medium
                        color: player.point.phase===text ? "#12354A" : "#516B7E"
                    }
                    Rectangle {
                        x: 2; y: 26; height: 6; width: Math.max(0,parent.width-4); radius: 3
                        color: parent.modelData.hold ? "#D6E1E8" : parent.modelData.name==="Advance" ? "#F1A450" : "#24AB9E"
                    }
                }
            }
            Slider {
                id: scrub
                objectName: "scrub"; Accessible.name: "Cycle time in seconds"
                anchors.left: parent.left; anchors.right: parent.right
                anchors.leftMargin: -8; anchors.rightMargin: -8
                height: 24; y: 17; padding: 0
                from: 0; to: player.duration; value: player.point.t
                stepSize: to/(player.record.chart.count-1)
                onMoved: { player.stop(); player.studio.seek(value/to) }
                background: Item {}
                handle: Rectangle {
                    width: 16; height: 16; radius: 8
                    x: scrub.visualPosition*(scrub.width-width); y: 4
                    color: "#FFFFFF"; border.width: 3; border.color: scrub.visualFocus ? "#00867A" : "#15394D"
                }
            }
        }
        Label {
            text: (player.point.t || 0).toFixed(3)+" / "+player.duration.toFixed(3)+" s"
            font.weight: Font.DemiBold; color: "#183B51"; font.pixelSize: 13
            Layout.preferredWidth: 118; horizontalAlignment: Text.AlignHCenter
        }
        Transport {
            id: loop; objectName: "loop"; checkable: true; glyph: "repeat"
            title: "Repeat cycle"
        }
        ComboBox {
            id: speedBox
            objectName: "speed"; Accessible.name: "Playback speed"
            model: ["0.25×","0.5×","1×","2×"]; currentIndex: 1
            Layout.preferredWidth: 83; implicitHeight: 33
            onActivated: { player.offset=player.fraction; player.started=Date.now() }
            background: Rectangle { color: "#F3F7F9"; border.color: speedBox.visualFocus ? "#018375" : "#D4E1E7"; radius: 6 }
            contentItem: Label {
                leftPadding: 5; color: "#183B51"; font.weight: Font.DemiBold; font.pixelSize: 13
                text: speedBox.displayText; verticalAlignment: Text.AlignVCenter
            }
        }
    }
}
