pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Popup {
    id: panel
    required property var shop
    readonly property var state: shop.state
    readonly property string route: state.values.process==="mill" ? "Milling" :
                                    state.values.process==="turn" ? "Turning" : "Turning + milling"
    function needs() {
        const r=state.result
        const d=r.dimensions
        if (!d) return ""
        const items=[]
        function mm(x) { return Number(x.toFixed(3)) }
        if (d.diameter!=null) items.push("Lathe Ø"+mm(d.diameter)+" × "+mm(d.length))
        if (state.values.process!=="turn")
            items.push("Mill "+mm(d.u ?? d.diameter)+" × "+mm(d.v ?? d.diameter)+" × "+mm(d.length))
        if (r.holes.length) {
            let diameter=0, land=0
            for (const bore of r.holes) {
                diameter=Math.max(diameter,bore.diameter_mm)
                land=Math.max(land,bore.length_mm)
            }
            items.push("Largest bore Ø"+mm(diameter),"Longest bore land "+mm(land))
        }
        return items.join("     /     ")
    }
    signal useSite(string site)
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(parent.width-66,1070)
    height: Math.min(parent.height-56,866)
    modal: true; focus: true; padding: 22
    background: Rectangle { color: "#F1F6F9"; radius: 13; border.color: "#C0D4DE" }
    Overlay.modal: Rectangle { color: "#9910293A" }
    component Copy: Label {
        textFormat: Text.PlainText; color: "#375871"; font.pixelSize: 13
        wrapMode: Text.Wrap; lineHeight: 1.14; Layout.fillWidth: true
    }
    component Heading: Copy {
        color: "#163A53"; font.weight: Font.DemiBold; font.pixelSize: 14
    }
    component Link: Button {
        id: link
        required property string url
        flat: true; padding: 0
        implicitHeight: 23; implicitWidth: contentItem.implicitWidth
        onClicked: Qt.openUrlExternally(url)
        contentItem: Label {
            text: link.text+" ↗"; font.pixelSize: 13; color: "#006A60"
            font.underline: link.hovered || link.visualFocus
            font.weight: Font.DemiBold; verticalAlignment: Text.AlignVCenter
        }
    }
    component Divider: Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#DCE7ED" }
    contentItem: ColumnLayout {
        spacing: 15
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                Layout.fillWidth: true; spacing: 4
                Heading { font.pixelSize: 23; text: "Compare UCL workshops" }
                Copy {
                    elide: Text.ElideMiddle; maximumLineCount: 1
                    text: panel.state.part.name+"   /   "+panel.route+"   /   Axis "+panel.state.values.axis+
                          "   /   "+(panel.state.result.stock ? "Stock "+panel.state.result.stock : "Check blank inputs")
                }
            }
            SmallButton { text: "Close"; objectName: "closeCompare"; onClicked: panel.close() }
        }
        Rectangle {
            visible: !!panel.state.result.dimensions
            Layout.fillWidth: true; implicitHeight: 43; radius: 7; color: "#16374D"
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16; spacing: 18
                Label { text: "Job dimensions  /  mm"; font.weight: Font.DemiBold; color: "#8EDED2"; font.pixelSize: 13 }
                Copy { text: panel.needs(); color: "white"; font.weight: Font.DemiBold }
            }
        }
        RowLayout {
            Layout.fillWidth: true; Layout.fillHeight: true; spacing: 14
            Repeater {
                model: panel.state.comparison
                Rectangle {
                    id: card
                    required property var modelData
                    readonly property var site: modelData.site
                    readonly property bool selected: panel.state.site===site.id
                    readonly property bool mech: site.id==="mechspace"
                    readonly property string ink: modelData.status==="review" ? "#885409" :
                                                  modelData.status==="screened" ? "#006356" : "#982E21"
                    Layout.fillWidth: true; Layout.preferredWidth: 1; Layout.fillHeight: true
                    color: "white"; radius: 10; border.color: selected ? "#048574" : "#CFDEE7"
                    border.width: selected ? 2 : 1
                    function formatChecks() {
                        const summary=[]
                        const topics={"limit_u":"Mill width","limit_v":"Mill height","limit_diameter":"Lathe Ø",
                                      "limit_length":"Length","limit_reach":"Reach","limit_tool_diameter":"Drill Ø"}
                        for (const k of Object.keys(topics)) {
                            if (site[k]) summary.push(topics[k]+" "+site[k])
                        }
                        return summary.length ? summary.join("   ·   ") : "No usable limits recorded"
                    }
                    ColumnLayout {
                        anchors.fill: parent; anchors.margins: 19; spacing: 11
                        RowLayout {
                            Heading { text: card.site.name; font.pixelSize: 20 }
                            Link { text: "UCL facility"; url: card.site.source }
                        }
                        Copy { text: card.site.location; font.pixelSize: 12 }
                        Rectangle {
                            Layout.fillWidth: true; implicitHeight: 34; radius: 6
                            color: Qt.alpha(card.ink,.09)
                            Label {
                                x: 10; anchors.verticalCenter: parent.verticalCenter
                                color: card.ink; text: card.modelData.title
                                font.weight: Font.DemiBold; font.pixelSize: 14
                            }
                        }
                        ScrollView {
                            id: area
                            Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                            contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                            ScrollBar.vertical.policy: ScrollBar.AsNeeded
                            ColumnLayout {
                                width: area.availableWidth-9; spacing: 7
                                Heading { text: card.site.route }
                                Copy { text: card.site.equipment }
                                Copy {
                                    text: card.mech ? "Technicians support assessed projects. Confirm training, machine configuration and availability."
                                          : "Mechanical Engineering is outside the listed departments. Check MECH0073 eligibility before requesting a job."
                                }
                                Divider {}
                                Heading { text: "Recorded working limits  /  mm" }
                                Copy {
                                    text: card.site.machine ? card.site.machine+(card.site.evidence ? " · "+card.site.evidence : "")
                                          : "Machine unassigned"
                                }
                                Copy { text: card.formatChecks(); font.weight: Font.DemiBold }
                                Copy {
                                    color: card.ink
                                    text: card.modelData.blockers[0] || card.modelData.notes[0] ||
                                          "Fits the entered limits. Confirm availability before booking."
                                }
                                Divider {}
                                RowLayout {
                                    visible: card.mech; Layout.fillWidth: true
                                    Heading { text: "Machine references" }
                                    Link { text: "Denford at UCL"; url: card.site.inventory || "" }
                                }
                                Copy {
                                    visible: card.mech
                                    text: "Denford lists these families. Check the installed variant. Pro figures below are for reference only."
                                }
                                Repeater {
                                    model: card.site.references || []
                                    ColumnLayout {
                                        required property var modelData
                                        Layout.fillWidth: true; spacing: 1
                                        Link { text: parent.modelData.label; url: parent.modelData.url }
                                        Copy { text: parent.modelData.detail; font.pixelSize: 12 }
                                    }
                                }
                                Heading { visible: !card.mech; text: "Technician consultation" }
                                Copy {
                                    visible: !card.mech
                                    text: "Ask G13 to check the drawing, workholding and usable machine limits. If agreed, follow the requisition process with grant details and supervisor signature."
                                }
                                Copy { visible: !card.mech; text: "biochemengfadfstaff@ucl.ac.uk"; color: "#006A60" }
                                Copy { visible: !card.mech; text: "UCL lists machine counts. Capacity and the specific machine remain unconfirmed." }
                            }
                        }
                        SmallButton {
                            Layout.fillWidth: true; primary: !card.selected
                            objectName: "choose-"+card.site.id
                            text: card.selected ? "Review "+card.site.name+" setup" : "Use "+card.site.name
                            onClicked: { panel.useSite(card.site.id); panel.close() }
                        }
                    }
                }
            }
        }
        Copy {
            font.pixelSize: 12
            text: "Machine references are separate from usable limits   ·   Sources checked "+
                  panel.state.setup.reviewed+"   ·   No live booking or inventory data"
        }
    }
}
