pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: editor
    required property var design
    required property int groupIndex
    readonly property var groups: ["Cylinder","Plunger","Plates","Duty"]
    readonly property var draft: design.state
    readonly property bool small: height<690
    property string help: ""
    signal pick(int index)
    onGroupIndexChanged: { help=""; scroll.contentItem.contentY=0 }
    color: "#FFFFFF"; border.color: "#D3E0E7"; radius: 10
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 15; spacing: editor.small ? 9 : 13
        RowLayout {
            spacing: 10
            Glyph { name: "inputs"; ink: "#00746C" }
            Label { text: "Parameters"; color: "#0E3249"; font.pixelSize: 18; font.weight: Font.DemiBold }
            Item { Layout.fillWidth: true }
            Label {
                text: editor.draft.dirty ? "Draft" : editor.draft.linked ? "Linked" : "Case"
                color: editor.draft.dirty ? "#A85513" : "#007468"; font.pixelSize: 12; font.bold: true
            }
        }
        Choices {
            objectName: "group"; options: editor.groups
            Layout.fillWidth: true; current: editor.groupIndex
            onChosen: index => editor.pick(index)
        }
        ScrollView {
            id: scroll
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true
            contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            Column {
                width: scroll.availableWidth; spacing: editor.small ? 5 : 9
                Repeater {
                    model: editor.design.fields
                    RowLayout {
                        id: line
                        required property var modelData
                        visible: editor.groups[editor.groupIndex]===modelData.group
                        width: parent.width; height: editor.small ? 34 : 39
                        spacing: 5
                        Label {
                            text: line.modelData.label; color: "#2C4A60"; font.pixelSize: 13
                            Layout.fillWidth: true; wrapMode: Text.Wrap
                        }
                        InputCell {
                            id: entry
                            Layout.preferredWidth: 150
                            prefix: "form-"; design: editor.design; field: line.modelData
                            onFocused: editor.help=line.modelData.note
                        }
                        Label {
                            text: line.modelData.unit==="fraction" ? "ratio" : line.modelData.unit
                            font.pixelSize: 12; color: "#526E83"; Layout.preferredWidth: 35
                        }
                    }
                }
                Label {
                    width: parent.width; topPadding: 4; font.pixelSize: 12
                    wrapMode: Text.Wrap; lineHeight: 1.2; color: "#506B7C"
                    text: editor.help || ["The bore sets the delivery area. Internal length follows the design stroke and clearances.",
                        "Groove pitch is measured between centres. Plunger clearance is radial.",
                        "Both plates share the same two ports. The rear plate also carries the rod opening.",
                        "Use ratios from 0 to 1. Only the disc drive accepts a non-zero ramp."][editor.groupIndex]
                }
            }
        }
        Rectangle { Layout.fillWidth: true; height: 1; color: "#DDE7ED" }
        Label { text: "CALCULATED"; color: "#516D80"; font.pixelSize: 11; font.bold: true; font.letterSpacing: 1.2 }
        Column {
            Layout.fillWidth: true
            Repeater {
                model: editor.design.calculated
                RowLayout {
                    id: row
                    required property var modelData
                    visible: ["stroke_mm","length_mm","barrel_od_mm","plunger_od_mm","rod_length_mm"].includes(modelData.key)
                    height: editor.small ? 23 : 27; width: parent.width
                    Label { text: row.modelData.label; Layout.fillWidth: true; font.pixelSize: 13; color: "#36566C" }
                    Label {
                        color: "#006C65"; font.pixelSize: 13; font.weight: Font.DemiBold
                        text: editor.draft.geometryError ? "—" : (editor.draft.derived[row.modelData.key] ?? 0).toFixed(3)+" mm"
                    }
                }
            }
        }
    }
}
