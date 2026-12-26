pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: pane
    objectName: "trace"
    required property var studio
    required property var record
    required property var point
    required property var phases
    signal inspecting()
    property int selected: 0
    readonly property string channel: ["q", "z", "speed", "rpm"][selected]
    readonly property string unit: ["L/min", "mm", "mm/s", "rpm"][selected]
    readonly property color ink: ["#007D75", "#4264BF", "#95509E", "#AD5515"][selected]
    readonly property real duration: record.fine.cycle_s
    readonly property real value: point[channel] ?? 0
    readonly property real fraction: (point.t || 0)/duration
    readonly property bool compact: height < 315
    readonly property int columns: Math.max(1, Math.round(plot.width * Screen.devicePixelRatio))
    // Draw the envelope only when the channel or pixel grid changes.
    readonly property var seriesData: studio.series(channel, columns)
    readonly property int divisions: Math.max(4, Math.min(12, Math.floor(plot.width/96)))
    function yPos(v) { return plot.height * (seriesData.hi - v)/(seriesData.hi - seriesData.lo) }
    function tick(v) {
        if (v === 0) return "0"
        if (Math.abs(v) >= 10000 || Math.abs(v) < 0.001) return v.toExponential(1)
        return String(Number(v.toFixed(5)))
    }
    color: "white"; border.color: "#D5E1E7"; radius: 10
    RowLayout {
        id: head
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
        anchors.leftMargin: 20; anchors.rightMargin: 16; anchors.topMargin: pane.compact ? 10 : 15
        spacing: 14
        Rectangle { width: 4; height: 18; radius: 2; color: pane.ink }
        Label {
            text: ["Ideal outlet flow", "Absolute position", "Piston velocity", "Shaft speed"][pane.selected]
            font.pixelSize: 17; font.weight: Font.DemiBold; color: "#102F43"
        }
        Label {
            text: pane.value.toFixed(pane.selected === 1 ? 3 : 2) + " " + pane.unit
            font.pixelSize: 15; font.weight: Font.DemiBold; color: pane.ink
        }
        Item { Layout.fillWidth: true }
        Choices {
            objectName: "quantity"
            implicitWidth: Math.min(355,pane.width*.45)
            options: ["Flow", "Position", "Velocity", "Shaft"]; current: pane.selected
            onChosen: index => pane.selected = index
        }
    }
    Item {
        id: plot
        objectName: "chart"
        anchors.top: head.bottom; anchors.topMargin: pane.compact ? 16 : 24
        anchors.left: parent.left; anchors.leftMargin: 73
        anchors.right: parent.right; anchors.rightMargin: 37
        anchors.bottom: parent.bottom; anchors.bottomMargin: pane.compact ? 49 : 57
        // All geometry below shares this exact data rectangle, in logical pixels.
        Repeater {
            model: pane.phases
            Rectangle {
                required property var modelData
                x: modelData.lo*plot.width
                width: (modelData.hi-modelData.lo)*plot.width; height: plot.height
                color: modelData.hold ? "#F0F4F7" : "#FBFDFE"
            }
        }
        Repeater {
            model: pane.divisions + 1
            Rectangle {
                id: vertical
                required property int index
                x: Math.round(plot.width * index/pane.divisions)
                width: 1; height: plot.height; color: "#E3EBEF"
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter; y: plot.height + 7
                    font.pixelSize: 12; color: "#455E71"
                    text: (pane.duration * vertical.index/pane.divisions).toFixed(3)
                }
            }
        }
        Repeater {
            model: pane.seriesData.ticks || []
            Rectangle {
                id: horizontal
                required property real modelData
                required property int index
                readonly property bool sparse: plot.height < (pane.seriesData.ticks.length-1)*20
                y: Math.round(pane.yPos(modelData))
                height: 1; width: plot.width
                color: modelData === 0 ? "#95AEBB" : "#DBE5EB"
                Label {
                    anchors.right: parent.left; anchors.rightMargin: 9
                    anchors.verticalCenter: parent.verticalCenter
                    font.pixelSize: 12; color: "#455E71"
                    text: pane.tick(horizontal.modelData)
                    visible: !horizontal.sparse || horizontal.index%2 === 0
                }
            }
        }
        Label {
            anchors.centerIn: parent; anchors.horizontalCenterOffset: -plot.width/2 - 54
            text: pane.unit; color: "#425D71"; font.weight: Font.Medium
            font.pixelSize: 12; rotation: -90
        }
        Label {
            anchors.horizontalCenter: parent.horizontalCenter
            y: plot.height + (pane.compact ? 26 : 30)
            text: "Cycle time (s)"; font.weight: Font.Medium; font.pixelSize: 12; color: "#425D71"
        }
        Profile {
            anchors.fill: parent
            dataset: pane.seriesData; fraction: pane.fraction; value: pane.value; ink: pane.ink
            onScrub: f => { pane.inspecting(); pane.studio.seek(f) }
        }
    }
}
