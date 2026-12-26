pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: page
    required property var studio
    required property var record
    required property int view
    readonly property var design: studio.design
    readonly property var draft: design.state
    readonly property bool editing: view>=3
    readonly property bool playing: !!controls.item && (controls.item as Playback).playing
    signal inspect()
    readonly property bool driveView: view===5
    readonly property bool partOpen: design.selection>0 && (driveView || view===3 || (view===4 && sheet.partsTab))
    readonly property string fitNotice: draft.fits.filter(f=>f.low!=null && f.low<=0).map(
        f=>f.label+(f.high<0 ? " always has interference." : f.low<0 ? " may have interference." : " may reach zero clearance.")).join(" ")
    property int groupIndex: 0
    property int quick: draft.error ? 0 : 1
    readonly property var c: record["case"]
    readonly property var fine: record.fine || null
    readonly property var point: studio.cursor
    readonly property bool small: height < 705
    readonly property var phases: record.chart ? record.chart.phases : []
    spacing: small ? 12 : 16

    PartPanel {
        visible: page.partOpen
        Layout.preferredWidth: Math.min(390, Math.max(342,page.width*.27))
        Layout.fillHeight: true
        design: page.design
        onDismissed: {
            page.design.selectPart(0)
            if(page.view===4) sheet.tab=0
        }
    }
    DrivePanel {
        visible: page.driveView && !page.partOpen
        Layout.preferredWidth: Math.min(385, Math.max(340,page.width*.265))
        Layout.fillHeight: true
        studio: page.studio; record: page.record
        onInspecting: if (controls.item) (controls.item as Playback).stop()
    }
    Editor {
        visible: page.editing && !page.partOpen && !page.driveView
        Layout.preferredWidth: Math.min(364, Math.max(335,page.width*.26))
        Layout.fillHeight: true
        design: page.design; groupIndex: page.groupIndex
        onPick: index => page.groupIndex=index
    }
    Inspector {
        visible: !page.editing
        Layout.preferredWidth: Math.min(326,Math.max(290,page.width*0.225))
        Layout.fillHeight: true
        studio: page.studio; record: page.record
        onEditing: if (controls.item) (controls.item as Playback).stop()
    }
    ColumnLayout {
        Layout.fillWidth: true; Layout.fillHeight: true
        spacing: page.small ? 10 : 14
        Label {
            Layout.fillWidth: true; visible: text.length > 0 && !page.draft.dirty
            color: "#894115"; wrapMode: Text.Wrap
            text: [page.record.advisory, page.fitNotice, page.editing && page.record.default_features && page.record.action==="open"
                   ? "Motion case only. CAD features start from the project defaults." : "",
                   !page.fine && page.record.planned_n>1000 ? "Disc ramp requires "+page.record.planned_n+
                   " coarse intervals per beat." : ""].filter(Boolean).join(" ")
            font.weight: Font.Medium; font.pixelSize: 13
        }
        Rectangle {
            visible: page.editing && (page.draft.dirty || !!page.draft.error || page.draft.issue)
            Layout.fillWidth: true; implicitHeight: notice.implicitHeight+16
            color: "#FFF3E2"; radius: 6
            Label {
                id: notice
                x: 14; width: parent.width-28; anchors.verticalCenter: parent.verticalCenter
                color: "#7D4512"; font.pixelSize: 13; wrapMode: Text.Wrap; textFormat: Text.PlainText
                text: page.draft.error || (page.draft.issue ? page.draft.message :
                    (page.draft.incoming ? "Workbook edits received. " : "Draft preview. ")+
                    (page.fitNotice || "Apply to create a new case. Previous results stay on disk."))
            }
        }
        Sheet {
            id: sheet
            visible: page.view===4
            design: page.design
            Layout.fillWidth: true; Layout.fillHeight: true
            onSelected: group => page.groupIndex=["Cylinder","Plunger","Plates","Duty"].indexOf(group)
        }
        Assembly {
            visible: page.view===3 || page.driveView
            driveView: page.driveView
            onInspecting: if (controls.item) (controls.item as Playback).stop()
            studio: page.studio; record: page.record; moving: page.playing
            Layout.fillWidth: true; Layout.fillHeight: true
        }
        Rectangle {
            visible: page.view===0
            Layout.fillWidth: true; Layout.fillHeight: true
            Layout.preferredHeight: page.fine ? 300 : 410
            Layout.minimumHeight: 214
            Layout.maximumHeight: page.fine ? 425 : 485
            id: stage
            radius: 10; color: "#102B40"
            RowLayout {
                id: bar
                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                height: page.small ? 42 : 50; anchors.leftMargin: 18; anchors.rightMargin: 18
                spacing: 12
                Choices {
                    objectName: "quick"
                    options: ["Axial","+ Cutaway","+ Solid"]
                    current: page.quick; onChosen: index => page.quick=index
                    implicitHeight: 31; Layout.preferredWidth: 263
                }
                Rectangle {
                    implicitWidth: phaseLabel.implicitWidth+20; implicitHeight: 25; radius: 5
                    color: "#22495D"
                    Label {
                        id: phaseLabel; anchors.centerIn: parent; font.pixelSize: 12; font.weight: Font.DemiBold
                        color: "#B3F4E9"; text: page.fine ? page.point.phase : "Centred preview"
                    }
                }
                Item { Layout.fillWidth: true }
                Label {
                    text: page.fine ? "Position   "+page.point.z.toFixed(3)+" mm" : (page.quick ? "3D preview" : "Axial schematic")
                    color: page.fine ? "#FFD191" : "#B6C9D3"; font.weight: Font.Medium; font.pixelSize: 14
                }
                Rectangle { visible: !!page.fine; width: 1; height: 15; color: "#486778" }
                Label {
                    visible: !!page.fine
                    text: page.fine ? "Ideal outlet   "+page.point.q.toFixed(2)+" L/min" : ""
                    color: "#91EFE2"; font.weight: Font.Medium; font.pixelSize: 14
                }
            }
            SolidView {
                id: companion
                objectName: "cycleSolid"
                visible: page.quick!==0
                anchors.top: bar.bottom; anchors.bottom: stats.top
                anchors.right: parent.right; anchors.rightMargin: 1
                width: visible ? Math.min(parent.width*.37, Math.max(228,height*1.65)) : 0
                draft: page.draft; design: page.design
                onPicked: number => {
                    if(number) {
                        page.design.selectPart(number)
                        page.inspect()
                    }
                }
                position: page.fine ? page.point.z : page.c.length_mm/2
                mode: page.quick===1 ? 1 : 0; moving: page.playing
            }
            Section {
                id: section
                objectName: "cycleSection"
                anchors.left: parent.left; anchors.right: companion.left
                anchors.top: bar.bottom; anchors.bottom: stats.top
                anchors.leftMargin: 1; anchors.rightMargin: 1
                hardware: page.c; fine: page.fine; position: page.fine ? page.point.z : 0
            }
            component Metric: Column {
                required property string label
                required property string value
                Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: 3
                Label { text: parent.label; color: "#BCD1DF"; font.pixelSize: 12 }
                Label { text: parent.value; color: "#FFFFFF"; font.pixelSize: page.small ? 15 : 17; font.weight: Font.DemiBold }
            }
            RowLayout {
                id: stats
                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
                anchors.leftMargin: 19; anchors.rightMargin: 12
                height: page.small ? 56 : 66; spacing: 8
                Metric { label: page.fine ? "BDC position" : "Bore diameter"
                    value: (page.fine ? page.fine.bdc_mm.toFixed(3) : page.c.bore_mm)+" mm" }
                Metric { label: page.fine ? "TDC position" : "Rod diameter"
                    value: (page.fine ? page.fine.tdc_mm.toFixed(3) : page.c.rod_mm)+" mm" }
                Metric { label: page.fine ? "Cap delivery · ideal" : "Internal length"
                    value: page.fine ? page.fine.beat_mL[0].toFixed(3)+" mL" : page.c.length_mm.toFixed(3)+" mm" }
                Metric { label: !page.fine ? "Commanded stroke" : page.c.mode==="I" ? "Rear chamber" :
                        page.c.mode==="II" ? "Rear delivery · ideal" : "Make-up deficit"
                    value: !page.fine ? page.c.stroke_mm.toFixed(3)+" mm" : page.c.mode==="I" ? "Vented" :
                           (page.c.mode==="II" ? page.fine.beat_mL[1] : page.fine.makeup_mL_cycle).toFixed(3)+" mL" }
            }
        }
        Loader {
            id: controls
            active: !!page.fine; visible: active && page.view!==2 && page.view!==4 && !page.draft.dirty
            Layout.fillWidth: true; Layout.preferredHeight: page.small ? 58 : 66
            sourceComponent: Playback {
                studio: page.studio; record: page.record; phases: page.phases; point: page.point
            }
        }
        Loader {
            active: !!page.fine; visible: active && page.view<2
            Layout.fillHeight: true; Layout.fillWidth: true
            Layout.preferredHeight: 335; Layout.minimumHeight: 212
            sourceComponent: Trace {
                studio: page.studio; record: page.record; phases: page.phases; point: page.point
                onInspecting: if (controls.item) (controls.item as Playback).stop()
            }
        }
        Loader {
            active: page.view===2 && !!page.fine; visible: active
            Layout.fillHeight: true; Layout.fillWidth: true
            sourceComponent: Results { record: page.record }
        }
        RowLayout {
            visible: page.view===3
            Layout.fillWidth: true; spacing: 10
            Label {
                Layout.fillWidth: true; wrapMode: Text.Wrap
                color: "#405E71"; font.pixelSize: 12
                text: page.design.cadAvailable ? "Illustrative features   ·   STEP exports the five solids at BDC." :
                    "3D preview available. Enable STEP export with pear.py setup --cad."
            }
            SmallButton {
                visible: !!page.record.has_cad && !page.draft.dirty
                text: "CAD folder ↗"; onClicked: Qt.openUrlExternally(page.record.runUrl+"/cad")
            }
            SmallButton {
                objectName: "exportCad"; text: "Run + STEP"; enabled: page.design.cadAvailable && !page.draft.dirty && !page.draft.error
                onClicked: page.studio.calculateCad()
            }
        }
        Rectangle {
            visible: !page.fine && page.view===0
            Layout.fillHeight: true; Layout.fillWidth: true; Layout.minimumHeight: 201; Layout.preferredHeight: 260
            radius: 10; color: "white"; border.color: "#D4E1E7"
            Column {
                width: parent.width-56; anchors.centerIn: parent
                spacing: page.small ? 12 : 18
                RowLayout {
                    width: parent.width
                    Label { text: "Planned cycle"; font.weight: Font.DemiBold; font.pixelSize: 19; color: "#12354B" }
                    Item { Layout.fillWidth: true }
                    Label {
                        text: (page.c.mode==="II" ? "2 beats" : "1 beat")+"    /    "+page.record.plan.seconds.toFixed(3)+" s"
                        font.weight: Font.DemiBold; color: "#006F66"
                    }
                }
                Label {
                    width: parent.width; wrapMode: Text.Wrap; color: "#38596C"; lineHeight: 1.25
                    text: page.c.mode === "II" ? "One mechanical cycle covers two beats. The cap and rod sides deliver in turn, with a hold after each move."
                        : page.c.mode === "I" ? "One mechanical cycle covers one beat. The rear is vented. The return stroke refills the cap."
                        : "One mechanical cycle covers one beat. The return transfers fluid internally and leaves a make-up deficit."
                }
                RowLayout {
                    width: parent.width; spacing: 4
                    Repeater {
                        model: page.record.plan.phases
                        Rectangle {
                            id: interval
                            required property var modelData
                            readonly property bool hold: modelData.name.endsWith("hold")
                            readonly property bool advance: modelData.name==="Advance"
                            Layout.fillWidth: true; Layout.preferredWidth: 100*modelData.seconds/page.record.plan.seconds
                            Layout.preferredHeight: page.small ? 61 : 77
                            color: hold ? "#F1F5F8" : advance ? "#FEF3E6" : "#E3F4F0"; radius: 5
                            Rectangle {
                                width: parent.width; height: 4; radius: 2
                                color: interval.hold ? "#BACDD7" : interval.advance ? "#E9973B" : "#009083"
                            }
                            Column {
                                anchors.centerIn: parent; spacing: 4
                                Label { text: interval.modelData.name; color: "#15384D"; font.weight: Font.DemiBold; anchors.horizontalCenter: parent.horizontalCenter }
                                Label { text: interval.modelData.seconds.toFixed(3)+" s"; color: "#445F71"; font.pixelSize: 13; anchors.horizontalCenter: parent.horizontalCenter }
                            }
                        }
                    }
                }
                Label {
                    text: "Run simulation to inspect prescribed motion and ideal flow. Pressure and loads are outside this model."
                    width: parent.width; wrapMode: Text.Wrap; color: "#415E71"; font.pixelSize: 13
                }
            }
        }
    }
}
