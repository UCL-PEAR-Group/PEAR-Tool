pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: assembly
    required property var studio
    required property var record
    required property bool moving
    readonly property var draft: studio.design.state
    readonly property bool verified: !!record.fine && !draft.dirty
    readonly property real position: verified ? (studio.cursor.z || 0) : (draft.derived.length_mm || 0)/2
    property int mode: 1
    property bool axial: mode===4
    property int selected: [1,0,2,3,4].indexOf(mode)
    radius: 10; color: "#102B40"; clip: true
    component Tag: Row {
        required property string label
        required property color tint
        spacing: 6
        Rectangle { width: 9; height: 9; radius: 2; color: parent.tint; anchors.verticalCenter: parent.verticalCenter }
        Label { color: "#D0DEE8"; font.pixelSize: 12; text: parent.label }
    }
    ColumnLayout {
        anchors.fill: parent; spacing: 0
        RowLayout {
            Layout.fillWidth: true; Layout.leftMargin: 16; Layout.rightMargin: 15; Layout.preferredHeight: 57
            Label { text: "Assembly"; color: "#F5F9FB"; font.pixelSize: 19; font.weight: Font.DemiBold }
            Item { Layout.fillWidth: true }
            Choices {
                objectName: "cut"
                options: ["Cutaway","Solid","Exploded","Piston","Axial"]
                Layout.preferredWidth: Math.min(510,assembly.width-158)
                current: assembly.selected
                onChosen: index => { assembly.mode=[1,0,2,3,4][index]; solid.home() }
            }
        }
        Item {
            Layout.fillHeight: true; Layout.fillWidth: true
            SolidView {
                id: solid
                objectName: "orbit"
                anchors.fill: parent
                visible: !assembly.axial
                draft: assembly.draft; position: assembly.position
                mode: assembly.mode; moving: assembly.moving
            }
            Section {
                anchors.fill: parent; anchors.margins: 15
                visible: assembly.axial && !assembly.draft.error
                hardware: assembly.draft.error ? null : assembly.draft.case
                fine: assembly.verified ? assembly.record.fine : null
                position: assembly.position
            }
            Label {
                visible: assembly.axial && !!assembly.draft.error
                text: assembly.draft.error || ""; color: "#FDD7A9"; anchors.centerIn: parent
            }
            Column {
                x: 17; y: 17; spacing: 5; visible: !assembly.axial && !assembly.draft.error
                Label {
                    color: "#E2F2FA"; font.pixelSize: 13; font.weight: Font.DemiBold
                    text: assembly.verified ? assembly.studio.cursor.phase : (assembly.draft.dirty ? "Draft" : "Centred preview")
                }
                Label {
                    text: "z   "+assembly.position.toFixed(3)+" mm"
                    color: "#FFCE85"; font.pixelSize: 14; font.weight: Font.DemiBold
                }
            }
            Row {
                anchors.bottom: parent.bottom; anchors.left: parent.left; anchors.margins: 15; spacing: 6
                visible: !assembly.axial
                SmallButton { dark: true; text: "−"; objectName: "zoomOut"; onClicked: solid.scaleBy(0.8); hint: "Zoom out" }
                SmallButton { dark: true; text: "+"; objectName: "zoomIn"; onClicked: solid.scaleBy(1.25); hint: "Zoom in" }
                SmallButton { dark: true; text: "Reset"; objectName: "home3d"; onClicked: solid.home() }
            }
            Row {
                anchors.bottom: parent.bottom; anchors.right: parent.right; anchors.margins: 15; spacing: 6
                visible: !assembly.axial
                SmallButton { dark: true; text: "Side"; objectName: "side"; onClicked: solid.camera(0,0) }
                SmallButton { dark: true; text: "Rod end"; objectName: "rear"; onClicked: solid.camera(-90,0) }
                SmallButton { dark: true; text: "Cap end"; objectName: "cap"; onClicked: solid.camera(90,0) }
            }
        }
        RowLayout {
            Layout.preferredHeight: 42; Layout.leftMargin: 16; Layout.rightMargin: 16; spacing: 16
            Tag { visible: !assembly.axial; label: "Barrel"; tint: "#B8CFDF" }
            Tag { visible: !assembly.axial; label: "Plates"; tint: "#40B9BC" }
            Tag { visible: !assembly.axial; label: "Plunger"; tint: "#FFAC4D" }
            Tag { visible: !assembly.axial; label: "Rod"; tint: "#E7F1F5" }
            Item { Layout.fillWidth: true }
            Label {
                color: "#BDD2DE"; font.pixelSize: 12
                text: assembly.axial ? "Axial dimensions to scale   ·   radial dimensions schematic" :
                    (assembly.mode===2 ? "Exploded spacing is illustrative" : "Drag to orbit   ·   Scroll to zoom")
            }
        }
    }
}
