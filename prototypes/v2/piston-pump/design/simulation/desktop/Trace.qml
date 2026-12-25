pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: pane
    required property var studio
    required property var record
    required property var point
    readonly property var graph: record.chart
    readonly property real fraction: point.t / record.fine.cycle_s
    color: "#FFFFFF"
    border.color: "#D8E2E7"
    radius: 12
    property bool playing: false
    property real started: 0
    function play() {
        if (playing) { playing = false; return }
        if (fraction >= 1) studio.select(0)
        started = Date.now() - fraction*record.fine.cycle_s*1000
        playing = true
    }
    function step(by) {
        playing = false
        studio.select(point.index + by)
    }
    Timer {
        running: pane.playing
        interval: 24
        repeat: true
        onTriggered: {
            let f = (Date.now() - pane.started)/(pane.record.fine.cycle_s*1000)
            pane.studio.seek(f)
            if (f>=1) pane.playing = false
        }
    }
    Shortcut { sequence: "Left"; onActivated: pane.step(-1) }
    Shortcut { sequence: "Right"; onActivated: pane.step(1) }
    Shortcut { sequence: "Home"; onActivated: pane.step(-pane.graph.count) }
    Shortcut { sequence: "End"; onActivated: pane.step(pane.graph.count) }
    component Key: Row {
        required property string label
        required property color hue
        spacing: 7
        Rectangle { width: 16; height: 3; color: parent.hue; anchors.verticalCenter: parent.verticalCenter }
        Label { text: parent.label; color: "#324F62"; font.pixelSize: 13; font.weight: Font.Medium }
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 17
        spacing: 4
        RowLayout {
            Layout.fillWidth: true
            spacing: 19
            Label { text: "Cycle traces"; color: "#102D3D"; font.pixelSize: 18; font.weight: Font.DemiBold }
            Item { Layout.fillWidth: true }
            Key { label: "Position"; hue: "#00786F" }
            Key { label: "Ideal outlet flow"; hue: "#6453B7" }
        }
        Image {
            id: plot
            objectName: "chart"
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 120
            Layout.preferredHeight: 230
            Layout.preferredWidth: 1
            fillMode: Image.Stretch
            source: pane.record.image
            cache: false
            asynchronous: true
            readonly property real xpos: width * (pane.graph.left + pane.fraction*(pane.graph.right-pane.graph.left))
            Rectangle {
                x: plot.xpos - 0.5; y: parent.height*.095
                height: parent.height*.79; width: 1.5; color: "#163448"
            }
            Repeater {
                model: ["z", "q"]
                Rectangle {
                    required property string modelData
                    readonly property var axis: pane.graph[modelData]
                    x: plot.xpos - width/2
                    y: plot.height * (axis.base-axis.span*(pane.point[modelData]-axis.low)/(axis.high-axis.low)) - height/2
                    width: 11; height: 11; radius: 6
                    color: modelData === "z" ? "#00786F" : "#6453B7"
                    border.width: 2; border.color: "white"
                }
            }
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.CrossCursor
                function move(x) {
                    pane.playing = false
                    pane.studio.seek((x/plot.width-pane.graph.left)/(pane.graph.right-pane.graph.left))
                }
                onPressed: mouse => move(mouse.x)
                onPositionChanged: mouse => { if (pressed) move(mouse.x) }
            }
        }
        RowLayout {
            spacing: 12
            Button {
                id: play
                objectName: "play"
                implicitWidth: 36; implicitHeight: 34
                Accessible.name: pane.playing ? "Pause playback" : "Play one cycle"
                contentItem: Text {
                    text: pane.playing ? "Ⅱ" : "▶"
                    color: "#FFFFFF"; font.family: "DejaVu Sans"; font.pixelSize: 15
                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    color: play.hovered ? "#026A66" : "#10364A"; radius: 6
                    border.color: play.visualFocus ? "#13C8AB" : "transparent"; border.width: 2
                }
                onClicked: pane.play()
            }
            Label {
                text: "Time  " + pane.point.t.toFixed(3) + " / " + pane.record.fine.cycle_s.toFixed(3) + " s"
                font.pixelSize: 13; font.weight: Font.Medium; color: "#203E52"
                Layout.preferredWidth: 145
            }
            Slider {
                id: scrub
                objectName: "scrub"
                Accessible.name: "Cycle time in seconds"
                Layout.fillWidth: true
                from: 0; to: pane.record.fine.cycle_s
                value: pane.point.t
                stepSize: to/(pane.graph.count-1)
                onMoved: { pane.playing = false; pane.studio.seek(value/to) }
                background: Rectangle {
                    x: scrub.leftPadding; y: scrub.topPadding + scrub.availableHeight/2 - 2
                    width: scrub.availableWidth; height: 4; radius: 2
                    color: "#DCE6EB"
                    Rectangle { width: scrub.visualPosition * parent.width; height: 4; radius: 2; color: "#00877B" }
                }
                handle: Rectangle {
                    x: scrub.leftPadding + scrub.visualPosition * (scrub.availableWidth - width)
                    y: scrub.topPadding + scrub.availableHeight/2 - height/2
                    width: 16; height: 16; radius: 8; color: scrub.visualFocus ? "#50D6BC" : "white"
                    border.color: "#00786F"; border.width: 3
                }
            }
            Label { text: pane.point.phase; color: "#405B6B"; font.pixelSize: 13; Layout.preferredWidth: 74; horizontalAlignment: Text.AlignRight }
        }
    }
}
