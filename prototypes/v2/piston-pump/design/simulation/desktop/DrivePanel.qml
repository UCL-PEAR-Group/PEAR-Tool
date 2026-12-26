pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: panel
    required property var studio
    required property var record
    signal inspecting()
    readonly property var design: studio.design
    readonly property var draft: design.state
    readonly property bool disc: draft.raw.drive==="disc"
    readonly property bool verified: !!record.fine && !draft.dirty
    readonly property var sample: studio.cursor
    readonly property real stroke: draft.derived.stroke_mm || 0
    readonly property bool compact: height<705
    readonly property var profile: verified ? studio.series("rpm",Math.ceil(width*Screen.devicePixelRatio)) : ({})
    radius: 10; color: "#FFFFFF"; border.color: "#D4E1E7"

    component Divider: Rectangle {
        Layout.fillWidth: true; implicitHeight: 1; color: "#DDE6EB"
    }
    component Description: Label {
        Layout.fillWidth: true; color: "#486477"
        wrapMode: Text.Wrap; font.pixelSize: 13; lineHeight: 1.14
    }
    component Value: RowLayout {
        id: field
        required property string title
        required property string reading
        Layout.fillWidth: true; spacing: 6
        Label { text: field.title; color: "#4D6476"; font.pixelSize: 13; Layout.fillWidth: true }
        Label { text: field.reading; color: "#163A51"; font.pixelSize: 14; font.weight: Font.DemiBold }
    }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: panel.compact ? 16 : 21
        spacing: panel.compact ? 9 : 13
        Label { text: "Actuator"; color: "#102F43"; font.pixelSize: 20; font.weight: Font.DemiBold }
        Choices {
            Layout.fillWidth: true; implicitHeight: 39
            objectName: "driveKind"; options: ["Leadscrew","Disc"]
            current: panel.disc ? 1 : 0
            onChosen: index => panel.design.edit("drive",index ? "disc" : "screw")
        }
        Description {
            text: panel.disc ? "The pin slides across the yoke. One revolution drives both strokes."
                             : "The screw turns in the fixed bearings. The nut and carriage reverse with the rod."
        }
        Value {
            title: "Commanded stroke"
            reading: panel.stroke ? panel.stroke.toFixed(3)+" mm" : "—"
        }
        Value {
            title: panel.disc ? "Pin radius" : "Screw lead"
            reading: panel.disc ? (panel.stroke ? (panel.stroke/2).toFixed(3)+" mm" : "—") : "12 mm/rev"
        }
        Value {
            visible: !panel.disc
            title: "Turns per stroke"
            reading: panel.stroke ? (panel.stroke/12).toFixed(4)+" rev" : "—"
        }
        RowLayout {
            visible: panel.disc; Layout.fillWidth: true
            Label { text: "Ramp fraction"; color: "#4D6476"; font.pixelSize: 13; Layout.fillWidth: true }
            InputCell {
                prefix: "drive-"; design: panel.design
                field: panel.design.fields.find(f=>f.key==="disc_ramp")
                Layout.preferredWidth: 182
            }
        }
        Description {
            visible: panel.disc
            text: "Fraction of each move spent ramping at each end, from 0 to 0.5."
        }
        Divider {}
        RowLayout {
            Layout.fillWidth: true
            Label { text: "Shaft speed"; font.pixelSize: 16; font.weight: Font.DemiBold; color: "#163A51" }
            Item { Layout.fillWidth: true }
            Label {
                objectName: "driveRpm"; color: "#00766C"; font.pixelSize: 19; font.weight: Font.DemiBold
                text: panel.verified ? (panel.sample.rpm || 0).toFixed(2)+" rpm" : "—"
            }
        }
        ColumnLayout {
            visible: panel.verified
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: panel.compact ? 8 : 12
            Item {
                id: graph
                Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 55
                Layout.leftMargin: 47; Layout.rightMargin: 9; Layout.topMargin: 7; Layout.bottomMargin: 2
                Repeater {
                    model: panel.profile.xy ? panel.record.chart.phases : []
                    Rectangle {
                        required property var modelData
                        x: modelData.lo*graph.width; width: (modelData.hi-modelData.lo)*graph.width
                        height: graph.height; color: modelData.hold ? "#EDF3F7" : "#F8FBFC"
                    }
                }
                Repeater {
                    model: !panel.profile.xy ? [] : (panel.profile.lo<0 && panel.profile.hi>0
                        ? [panel.profile.lo,0,panel.profile.hi] : [panel.profile.lo,panel.profile.hi])
                    Rectangle {
                        id: rule
                        required property real modelData
                        y: graph.height*(panel.profile.hi-modelData)/(panel.profile.hi-panel.profile.lo)
                        width: graph.width; height: 1; color: modelData===0 ? "#9AB1BF" : "#DAE4E8"
                        Label {
                            anchors.right: parent.left; anchors.rightMargin: 5; anchors.verticalCenter: parent.verticalCenter
                            text: String(Number(rule.modelData.toFixed(3))); font.pixelSize: 11; color: "#4E687A"
                        }
                    }
                }
                Profile {
                    anchors.fill: parent
                    objectName: "driveProfile"
                    dataset: panel.profile; ink: "#007D75"
                    fraction: panel.verified ? (panel.sample.t || 0)/panel.record.fine.cycle_s : 0
                    value: panel.sample.rpm || 0
                    onScrub: f => { panel.inspecting(); panel.studio.seek(f) }
                }
            }
            RowLayout {
                Layout.leftMargin: 47; Layout.fillWidth: true; Layout.bottomMargin: 3
                Label { text: "0 s"; font.pixelSize: 11; color: "#4E687A" }
                Item { Layout.fillWidth: true }
                Label {
                    text: panel.verified ? panel.record.fine.cycle_s.toFixed(3)+" s" : ""
                    font.pixelSize: 11; color: "#4E687A"
                }
            }
            Value { title: "Angle from BDC"; reading: ((panel.sample.angleRad || 0)*180/Math.PI).toFixed(2)+"°" }
            Value { title: "Angular acceleration"; reading: (panel.sample.alpha || 0).toFixed(2)+" rad/s²" }
            Value { title: "Rod velocity"; reading: (panel.sample.speed || 0).toFixed(2)+" mm/s" }
        }
        Description {
            visible: !panel.verified
            text: panel.draft.dirty ? "Apply inputs and run to update the shaft trace." : "Run the simulation for shaft speed, angle and rod velocity."
        }
        Item { visible: !panel.verified; Layout.fillHeight: true }
        Divider {}
        Description {
            text: "Study 28 / 29   ·   Prescribed motion only. Drive hardware is illustrative and excluded from STEP export."
            font.pixelSize: 12
        }
    }
}
