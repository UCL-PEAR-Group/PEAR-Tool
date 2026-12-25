pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Dialog {
    id: dlg
    required property var studio
    required property var hardware
    property int route: 0
    property int timing: 0
    property bool failed: false
    readonly property string mode: ["I","II","III"][route]
    readonly property real fraction: [0.4,0.5,0.6][timing]
    readonly property var check: visible ? studio.previewDuty(mode, flow.number, rate.number, fraction) : ({error:"",stroke_mm:0})
    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true; width: 520; padding: 24
    background: Rectangle { radius: 12; color: "white"; border.color: "#C9D9E1" }
    function begin() {
        failed=false
        route=["I","II","III"].indexOf(hardware.mode)
        timing=[0.4,0.5,0.6].indexOf(hardware.move_fraction)
        flow.set(hardware.flow_L_min)
        rate.set(hardware.rate_bpm)
        open()
    }
    component Heading: Label { color: "#17374B"; font.weight: Font.DemiBold; font.pixelSize: 14 }
    component NumberInput: ColumnLayout {
        id: entry
        required property string title
        required property string unit
        required property real low
        required property real high
        required property real increment
        required property string fieldName
        readonly property real number: Number(input.text)
        function set(v) { input.text=String(v) }
        spacing: 2
        RowLayout {
            Heading { text: entry.title; Layout.fillWidth: true }
            TextField {
                id: input
                objectName: entry.fieldName
                Accessible.name: entry.title + " in " + entry.unit
                horizontalAlignment: Text.AlignRight
                Layout.preferredWidth: 100; selectByMouse: true
                validator: RegularExpressionValidator { regularExpression: /[0-9]+([.][0-9]*)?/ }
                font.pixelSize: 15; color: "#123548"
                background: Rectangle { color: "#F5F8FA"; border.color: input.activeFocus ? "#008477" : "#C1D1DA"; radius: 5 }
            }
            Label { text: entry.unit; Layout.preferredWidth: 43; color: "#496374" }
        }
        RowLayout {
            Label { text: entry.low; color: "#456478"; font.pixelSize: 12 }
            Slider {
                id: scale
                Accessible.name: entry.title
                Layout.fillWidth: true; from: entry.low; to: entry.high
                stepSize: entry.increment; snapMode: Slider.SnapAlways
                value: entry.number
                onMoved: entry.set(Number(value.toFixed(2)))
                background: Rectangle {
                    x: scale.leftPadding; y: scale.topPadding+scale.availableHeight/2-2
                    width: scale.availableWidth; height: 4; radius: 2; color: "#DCE6EB"
                    Rectangle { width: scale.visualPosition*parent.width; height: 4; radius: 2; color: "#018378" }
                }
                handle: Rectangle {
                    x: scale.leftPadding + scale.visualPosition * (scale.availableWidth - width)
                    y: scale.topPadding+scale.availableHeight/2-height/2
                    width: 16; height: 16; radius: 8; color: "white"; border.color: "#007D73"; border.width: 3
                }
            }
            Label { text: entry.high; color: "#456478"; font.pixelSize: 12 }
        }
    }
    contentItem: ColumnLayout {
        spacing: 13
        Heading { text: "Edit operating duty"; font.pixelSize: 21 }
        Label { text: "The cylinder and drive stay fixed. Apply to create a new case."
            color: "#465F70"; Layout.fillWidth: true; wrapMode: Text.Wrap }
        Heading { text: "Operating mode" }
        Choices {
            objectName: "mode"; Layout.fillWidth: true; options: ["I   Single","II   Parallel","III   Transfer"]
            current: dlg.route; onChosen: index => dlg.route=index
        }
        NumberInput { id: flow; fieldName: "flowField"; title: "Mean flow"; unit: "L/min"; low: 2; high: 7; increment: 0.1; Layout.fillWidth: true }
        NumberInput { id: rate; fieldName: "rateField"; title: "Heart rate"; unit: "bpm"; low: 40; high: 180; increment: 1; Layout.fillWidth: true }
        Heading { text: dlg.mode==="II" ? "Move / hold per beat" : "Advance / return per beat" }
        Choices {
            objectName: "timing"; Layout.fillWidth: true; options: ["40% / 60%","50% / 50%","60% / 40%"]
            current: dlg.timing; onChosen: index => dlg.timing=index
        }
        Rectangle {
            readonly property bool problem: !!dlg.check.error || dlg.failed
            Layout.fillWidth: true; implicitHeight: Math.max(54, message.implicitHeight+20)
            color: problem ? "#FFF1E9" : "#E6F4F1"; radius: 6
            Label {
                id: message; anchors.centerIn: parent; width: parent.width-24; wrapMode: Text.Wrap
                font.weight: Font.Medium; font.pixelSize: 14; color: parent.problem ? "#953E1B" : "#00685E"
                text: dlg.failed ? (dlg.studio.design.state.message || "Reopen the case and check the requested duty.") : dlg.check.error ||
                    "Required stroke   "+dlg.check.stroke_mm.toFixed(3)+" mm     /     Design   "+dlg.hardware.design_stroke_mm.toFixed(3)+" mm"
            }
        }
        RowLayout {
            Item { Layout.fillWidth: true }
            Button { text: "Cancel"; flat: true; onClicked: dlg.close() }
            Button {
                id: apply
                objectName: "applyDuty"; text: dlg.studio.design.state.linked ? "Apply and sync" : "Apply as new case"
                enabled: !dlg.check.error && !dlg.failed
                implicitWidth: 159; implicitHeight: 38
                background: Rectangle { radius: 6; color: apply.enabled ? apply.hovered ? "#005D56" : "#00766B" : "#8BA5AA" }
                contentItem: Label { text: apply.text; color: "white"; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                onClicked: {
                    if (!dlg.studio.applyDuty(dlg.mode,flow.number,rate.number,dlg.fraction))
                        dlg.failed = true
                }
            }
        }
    }
}
