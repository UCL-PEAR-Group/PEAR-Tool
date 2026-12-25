pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: pane
    required property var record
    readonly property var fine: record.fine
    color: "white"; border.color: "#D5E1E7"; radius: 10
    component Heading: Label { font.pixelSize: 18; font.weight: Font.DemiBold; color: "#103248" }
    component Note: Label {
        width: parent.width; textFormat: Text.PlainText; color: "#3C576B"
        wrapMode: Text.Wrap; font.pixelSize: 13; lineHeight: 1.25
    }
    component Rule: Rectangle { width: parent.width; color: "#D9E4EA"; height: 1 }
    component Metric: Rectangle {
        id: metric
        required property string title
        required property string value
        Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 75
        color: "#F1F6F8"; radius: 6
        Column {
            id: metricText
            anchors.left: parent.left; anchors.leftMargin: 15; anchors.verticalCenter: parent.verticalCenter; spacing: 6
            Label { text: metric.title; color: "#415E70"; font.pixelSize: 13 }
            Label { text: metric.value; color: "#10384A"; font.pixelSize: 18; font.weight: Font.DemiBold }
        }
    }
    ScrollView {
        id: scroll
        anchors.fill: parent; anchors.margins: 12; clip: true
        contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        Column {
            x: 12; topPadding: 10; bottomPadding: 14; width: scroll.availableWidth-24; spacing: 15
            Heading { text: "Prescribed motion" }
            GridLayout {
                width: parent.width; columns: 3; columnSpacing: 10; rowSpacing: 10
                Metric { title: "Ideal mean flow"; value: pane.fine.ideal_mean_L_min.toFixed(3)+" L/min" }
                Metric { title: "Peak ideal flow"; value: pane.fine.sampled_peak_L_min.toFixed(3)+" L/min" }
                Metric { title: "Cycle duration"; value: pane.fine.cycle_s.toFixed(4)+" s" }
                Metric { title: "Peak piston speed"; value: pane.fine.sampled_peak_speed_mm_s.toFixed(3)+" mm/s" }
                Metric { title: "Peak acceleration"; value: pane.fine.sampled_peak_acceleration_m_s2.toFixed(4)+" m/s²" }
                Metric { title: "Peak output speed"; value: pane.fine.sampled_peak_output_rpm.toFixed(2)+" rpm" }
            }
            Note { text: "Peaks are sampled on the fine grid. Outlet flow assumes ideal displacement. Actual delivery, pressure, motor load and stress require separate analysis." }
            Rule {}
            Heading { text: "Verification" }
            Note {
                text: "Intervals per beat    "+pane.record.coarse_n+"   →   "+pane.fine.intervals_per_beat
                    +"\nRelative beat volume error   "+pane.fine.beat_volume_relative_error.toExponential(3)
                    +"\nMaximum flow balance residual   "+pane.fine.max_balance_residual_m3_s.toExponential(3)+" m³/s"
            }
            Note { text: "The run files match the manifest. Both motion summaries were recomputed from the recorded samples." }
            Rule {}
            Heading { text: "Run record" }
            Note {
                text: "Case SHA-256    "+pane.record.case_hash+"\nRevision    "+pane.record.revision+
                    "\nPython  "+pane.record.python+"    /    NumPy  "+pane.record.packages.numpy+"    /    Matplotlib  "+pane.record.packages.matplotlib
            }
            Note {
                color: "#006F66"
                text: "Geometry  G1.8–11, F2.17–24    /    Timing  F2.122–131    /    "+
                    (pane.record["case"].drive==="screw" ? "Screw  F2.138–140, F2.169–170" : "Disc  Study 28")+
                    "\nIdeal flow  G1.21–24, G1.31–39, F2.21"
            }
        }
    }
}
