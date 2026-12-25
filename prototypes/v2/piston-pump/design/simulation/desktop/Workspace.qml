pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: page
    required property var studio
    required property var record
    readonly property var c: record["case"]
    readonly property var fine: record.fine || null
    readonly property var point: studio.cursor
    readonly property color ink: "#142F41"
    readonly property color muted: "#516978"
    spacing: 0

    component Caption: Label {
        font.pixelSize: 11; font.weight: Font.Bold; font.letterSpacing: 1.4
        color: "#007467"
    }
    component Rule: Rectangle { width: parent.width; height: 1; color: "#E0E7EB" }
    component Field: RowLayout {
        required property string label
        required property string value
        property bool highlight: false
        width: parent.width; height: page.height < 700 ? 25 : 29
        Label {
            text: parent.label; color: page.muted; font.pixelSize: 13
            Layout.fillWidth: true; elide: Text.ElideRight
        }
        Label {
            text: parent.value; color: parent.highlight ? "#00776B" : page.ink
            font.pixelSize: 13; font.weight: Font.DemiBold
        }
    }
    component Metric: Column {
        required property string label
        required property string value
        property color hue: "#F1F6F9"
        spacing: 4
        Label { text: parent.label; color: "#B0C6D2"; font.pixelSize: 12 }
        Label { text: parent.value; color: parent.hue; font.pixelSize: 17; font.weight: Font.DemiBold }
    }
    function mm(num) { return Number(num.toFixed(3))+" mm" }

    Rectangle {
        Layout.fillHeight: true; Layout.preferredWidth: Math.min(305,Math.max(275,page.width*.226))
        color: "#FFFFFF"
        Rectangle { width: 1; height: parent.height; color: "#D8E2E7"; anchors.right: parent.right }
        ScrollView {
            id: scroll
            anchors.fill: parent
            contentWidth: availableWidth
            clip: true
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            Column {
                x: 22; width: scroll.availableWidth-44
                topPadding: 21; bottomPadding: 17; spacing: page.height < 700 ? 11 : 15
                Column {
                    width: parent.width; spacing: 6
                    Caption { text: "STUDY 30   /   "+page.c.source.toUpperCase() }
                    Label {
                        width: parent.width; text: page.record.name; textFormat: Text.PlainText
                        elide: Text.ElideMiddle; font.pixelSize: 19; font.weight: Font.DemiBold; color: page.ink
                    }
                    Label { text: "Case SHA-256   "+page.record.case_hash.slice(0,12); font.pixelSize: 12; color: page.muted }
                }
                Rule {}
                Column {
                    width: parent.width; spacing: 2
                    Caption { text: "OPERATING DUTY"; bottomPadding: 6 }
                    Field { label: "Mean target"; value: page.c.flow_L_min+" L/min" }
                    Field { label: "Heart rate"; value: page.c.rate_bpm+" bpm" }
                    Field { label: "Mode "+page.c.mode; value: ({"I":"Single","II":"Parallel","III":"Rod to cap"})[page.c.mode] }
                    Field { label: "Drive"; value: page.c.drive === "screw" ? "Leadscrew" : "Adjustable disc" }
                    Field { label: page.c.mode === "II" ? "Move / hold" : "Advance / return"
                            value: Math.round(page.c.move_fraction*100)+"% / "+Math.round(100-page.c.move_fraction*100)+"%" }
                    Field { visible: page.c.drive === "disc"; label: "Ramp fraction"; value: page.c.disc_ramp.toFixed(4) }
                    Field { label: "Commanded stroke"; value: page.mm(page.c.stroke_mm); highlight: true }
                }
                Rule {}
                Column {
                    width: parent.width; spacing: 2
                    Caption { text: "COMMON HARDWARE"; bottomPadding: 6 }
                    Field { label: "Bore / rod"; value: page.c.bore_mm+" / "+page.c.rod_mm+" mm" }
                    Field { label: "Plunger thickness"; value: page.mm(page.c.plunger_mm) }
                    Field { label: "Rear / cap gaps"; value: page.c.rod_gap_mm+" / "+page.c.cap_gap_mm+" mm" }
                    Field { label: "Internal length"; value: page.mm(page.c.length_mm) }
                    Field { label: "Total travel"; value: page.mm(page.record.geometry.available_mm) }
                    Field { label: "Centred limit"; value: page.mm(page.record.geometry.centred_mm) }
                    Field { label: "Design stroke"; value: page.mm(page.c.design_stroke_mm) }
                    Field { label: "Utilisation ceiling"; value: Number((page.c.utilisation*100).toFixed(2))+"%" }
                }
                Rule {}
                Label {
                    width: parent.width; wrapMode: Text.Wrap; font.pixelSize: 12; color: page.muted; lineHeight: 1.24
                    text: "Prescribed motion only. Pressure, net delivery, motor load and stress remain pending."
                }
            }
        }
    }
    ColumnLayout {
        Layout.fillWidth: true; Layout.fillHeight: true; Layout.margins: page.height < 700 ? 12 : 20
        spacing: page.height < 700 ? 10 : 16
        Label {
            Layout.fillWidth: true; visible: text.length > 0
            color: "#814312"; text: page.record.advisory; wrapMode: Text.Wrap
            font.weight: Font.Medium; font.pixelSize: 13
        }
        Rectangle {
            id: sectionBox
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredHeight: 330; Layout.minimumHeight: 244
            Layout.maximumHeight: 405
            color: "#102B3C"; radius: 12
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 17; spacing: 5
                RowLayout {
                    Layout.fillWidth: true; spacing: 14
                    Label { text: "Cylinder section"; font.pixelSize: 18; font.weight: Font.DemiBold; color: "white" }
                    Label { text: "Axial schematic"; font.pixelSize: 12; color: "#ACC2CE" }
                    Item { Layout.fillWidth: true }
                    Label {
                        text: page.fine ? "Position   " + page.point.z.toFixed(3)+" mm" : "Rear plane at 0 mm"
                        color: "#FFDB9D"; font.weight: Font.DemiBold; font.pixelSize: 14
                    }
                    Label {
                        text: page.fine ? "Ideal outlet   " + page.point.q.toFixed(2)+" L/min" : ""
                        color: "#E3EBF0"; font.weight: Font.Medium; font.pixelSize: 14
                    }
                }
                Section {
                    Layout.fillWidth: true; Layout.fillHeight: true
                    hardware: page.c; fine: page.fine; position: page.fine ? page.point.z : 0
                }
                Rectangle { Layout.fillWidth: true; height: 1; color: "#345163" }
                RowLayout {
                    Layout.fillWidth: true; Layout.topMargin: 6
                    Metric { label: "BDC  ·  absolute"; value: page.fine ? page.fine.bdc_mm.toFixed(3)+" mm" : "—"; Layout.fillWidth: true }
                    Metric { label: "TDC  ·  absolute"; value: page.fine ? page.fine.tdc_mm.toFixed(3)+" mm" : "—"; Layout.fillWidth: true }
                    Metric { label: "Cap  ·  ideal"; value: page.fine ? page.fine.beat_mL[0].toFixed(3)+" mL" : "—"; Layout.fillWidth: true; hue: "#78E6CB" }
                    Metric {
                        label: page.c.mode==="I" ? "Rear chamber" : (page.c.mode==="II" ? "Rear  ·  ideal" : "Make-up deficit")
                        value: page.c.mode==="I" ? "Vented" : (!page.fine ? "—" : (page.c.mode==="II" ?
                               page.fine.beat_mL[1] : page.fine.makeup_mL_cycle).toFixed(3)+" mL")
                        Layout.fillWidth: true; hue: "#78E6CB"
                    }
                }
            }
        }
        Loader {
            Layout.fillHeight: true; Layout.fillWidth: true
            Layout.preferredHeight: 370; Layout.minimumHeight: 245
            sourceComponent: page.fine ? curves : ready
            Component { id: curves; Trace { studio: page.studio; record: page.record; point: page.point } }
            Component {
                id: ready
                Rectangle {
                    radius: 12; color: "white"; border.color: "#D8E2E7"
                    Column {
                        width: parent.width - 56
                        anchors.centerIn: parent; spacing: 14
                        Caption { text: "CALCULATION PLAN" }
                        Label { text: "One mechanical cycle"; font.pixelSize: 20; font.weight: Font.DemiBold; color: page.ink }
                        Label {
                            width: parent.width; color: page.muted; wrapMode: Text.Wrap; lineHeight: 1.2
                            text: page.c.mode === "II" ? "The cap and rear deliver on alternate beats. Each move ends in a hold. Inspect both pulse volumes before comparing their mean."
                                  : page.c.mode === "I" ? "The cap delivers once per beat. The rear is vented. The return stroke refills the cap."
                                  : "The cap delivers once per beat. The return transfers fluid internally and leaves a make-up deficit."
                        }
                        Rule {}
                        Label {
                            width: parent.width; color: page.muted; wrapMode: Text.Wrap; lineHeight: 1.2
                            text: "Run computes 1,000 and 2,000 intervals per beat. The verified fine trace drives the section and plot. Each run saves a new record."
                        }
                        Label {
                            color: "#006E65"; font.pixelSize: 12; font.weight: Font.DemiBold
                            text: "Geometry  F2.17–24     /     Timing  F2.122–131     /     " +
                                  (page.c.drive === "screw" ? "Leadscrew  F2.138–140, F2.169–170" : "Disc  Study 28")
                        }
                    }
                }
            }
        }
    }
}
