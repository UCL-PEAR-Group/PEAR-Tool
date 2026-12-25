pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: panel
    signal editing()
    required property var studio
    required property var record
    readonly property var c: record["case"]
    readonly property color ink: "#143348"
    readonly property color muted: "#415D70"
    readonly property bool small: height < 700
    color: "white"; radius: 10; border.color: "#D4E0E7"
    function fmt(n) { return Number(n.toFixed(3)).toString() }

    component Group: Label {
        color: "#516D80"; font.pixelSize: 11; font.weight: Font.Bold; font.letterSpacing: 1.25
        topPadding: panel.small ? 3 : 6; bottomPadding: 4
    }
    component Rule: Rectangle { width: parent.width; height: 1; color: "#DFE8ED" }
    component RowValue: RowLayout {
        id: field
        required property string label
        required property string value
        property string unit: "mm"
        property bool highlight: false
        width: parent.width; height: panel.small ? 24 : 29; spacing: 6
        Label {
            text: field.label; font.pixelSize: 13; color: panel.muted
            Layout.fillWidth: true; elide: Text.ElideRight
        }
        Label {
            text: field.value; font.pixelSize: 14; font.weight: Font.DemiBold
            color: field.highlight ? "#00786E" : panel.ink
        }
        Label { visible: text.length > 0; text: field.unit; color: panel.muted; font.pixelSize: 12; Layout.preferredWidth: 27 }
    }
    component Duty: Rectangle {
        id: tile
        required property string title
        required property string value
        required property string unit
        color: "#F2F6F9"; radius: 7
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: panel.small ? 60 : 70
        Column {
            anchors.left: parent.left; anchors.leftMargin: 11; anchors.verticalCenter: parent.verticalCenter; spacing: 3
            Label { text: tile.title; color: panel.muted; font.pixelSize: 12; font.weight: Font.Medium }
            Row {
                spacing: 5
                Label { id: num; text: tile.value; color: panel.ink; font.pixelSize: 21; font.weight: Font.DemiBold }
                Label { text: tile.unit; color: panel.muted; font.pixelSize: 12; anchors.baseline: num.baseline }
            }
        }
    }
    RowLayout {
        id: titleRow
        anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right
        anchors.margins: 17; anchors.topMargin: panel.small ? 10 : 15
        spacing: 9
        Glyph { name: "inputs"; ink: "#007C73" }
        Label { text: "Case inputs"; color: panel.ink; font.pixelSize: 18; font.weight: Font.DemiBold }
        Item { Layout.fillWidth: true }
        Button {
            id: edit
            objectName: "editDuty"; text: "Edit duty"
            implicitWidth: 100; implicitHeight: 32; padding: 0; leftPadding: 0; rightPadding: 0
            contentItem: Row {
                leftPadding: 9; spacing: 6
                Glyph { name: "edit"; ink: "#00736A"; width: 16; height: 16; anchors.verticalCenter: parent.verticalCenter }
                Label { text: edit.text; color: "#006B64"; font.pixelSize: 13; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
            }
            background: Rectangle {
                color: edit.hovered ? "#CDEFE9" : "#E6F5F2"; radius: 6
                border.color: edit.visualFocus ? "#008479" : "transparent"
            }
            onClicked: { panel.editing(); editor.begin() }
        }
    }
    DutyEditor { id: editor; studio: panel.studio; hardware: panel.c }
    ScrollView {
        id: scroll
        anchors.fill: parent; anchors.topMargin: titleRow.y+titleRow.height+10; anchors.bottomMargin: 5
        contentWidth: availableWidth; clip: true
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        Column {
            x: 17; width: scroll.availableWidth-34; bottomPadding: 12
            spacing: panel.small ? 8 : 12
            Rule {}
            Column {
                width: parent.width; spacing: 4
                Group { text: "OPERATING POINT" }
                Rectangle {
                    width: parent.width; height: panel.small ? 36 : 41; radius: 6
                    color: "#E0F5F1"; border.color: "#ACDFD6"
                    Row {
                        anchors.verticalCenter: parent.verticalCenter; x: 11; spacing: 9
                        Glyph { name: "route"; width: 18; height: 18; ink: "#00756D" }
                        Label {
                            anchors.verticalCenter: parent.verticalCenter
                            text: panel.c.mode+"   "+({"I":"Single chamber","II":"Parallel delivery","III":"Rod-to-cap transfer"})[panel.c.mode]
                            font.pixelSize: 14; font.weight: Font.DemiBold; color: "#00655E"
                        }
                    }
                }
                RowLayout {
                    width: parent.width; spacing: 8
                    Duty { title: "Mean flow"; value: panel.fmt(panel.c.flow_L_min); unit: "L/min" }
                    Duty { title: "Heart rate"; value: panel.fmt(panel.c.rate_bpm); unit: "bpm" }
                }
                RowValue { label: "Drive"; value: panel.c.drive === "screw" ? "Leadscrew" : "Adjustable disc"; unit: "" }
                RowValue { label: panel.c.mode === "II" ? "Move / hold" : "Advance / return"
                    value: Math.round(panel.c.move_fraction*100)+"%  /  "+Math.round(100-panel.c.move_fraction*100)+"%"; unit: "" }
                RowValue { visible: panel.c.drive==="disc"; label: "Ramp fraction"; value: panel.c.disc_ramp.toFixed(4); unit: "" }
            }
            Rule {}
            Column {
                width: parent.width
                Group { text: "STROKE & TRAVEL" }
                RowValue { label: "Commanded stroke"; value: panel.fmt(panel.c.stroke_mm); highlight: true }
                Rectangle {
                    width: parent.width; height: 5; radius: 3; color: "#DFE9ED"
                    Rectangle { height: parent.height; radius: 3; color: "#00887D"; width: parent.width*Math.min(1,panel.c.stroke_mm/panel.c.design_stroke_mm) }
                    Accessible.role: Accessible.ProgressBar
                    Accessible.name: "Commanded stroke as a percentage of design stroke"
                    Accessible.description: (100*panel.c.stroke_mm/panel.c.design_stroke_mm).toFixed(1)+"%"
                }
                Item { height: 5; width: 1 }
                RowValue { label: "Design stroke"; value: panel.fmt(panel.c.design_stroke_mm) }
                RowValue { label: "Centred limit"; value: panel.fmt(panel.record.geometry.centred_mm) }
                RowValue { label: "Total travel"; value: panel.fmt(panel.record.geometry.available_mm) }
                RowValue { label: "Utilisation limit"; value: panel.fmt(panel.c.utilisation*100); unit: "%" }
            }
            Rule {}
            Column {
                width: parent.width
                Group { text: "FIXED GEOMETRY" }
                RowValue { label: "Cylinder bore"; value: panel.fmt(panel.c.bore_mm) }
                RowValue { label: "Piston rod diameter"; value: panel.fmt(panel.c.rod_mm) }
                RowValue { label: "Plunger thickness"; value: panel.fmt(panel.c.plunger_mm) }
                RowValue { label: "Internal length"; value: panel.fmt(panel.c.length_mm) }
                RowValue { label: "Rear clearance"; value: panel.fmt(panel.c.rod_gap_mm) }
                RowValue { label: "Cap clearance"; value: panel.fmt(panel.c.cap_gap_mm) }
            }
        }
    }
}
