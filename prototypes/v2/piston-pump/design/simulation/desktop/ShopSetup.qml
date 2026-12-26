pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: panel
    required property var shop
    readonly property var raw: shop.state.values
    readonly property bool mill: raw.process==="mill"
    readonly property bool turn: raw.process==="turn"
    readonly property var tube: shop.state.result.tube || ({})
    readonly property bool hollow: shop.state.featureInputs.stock_mode==="tube"
    readonly property string u: raw.axis==="X" ? "Y" : "X"
    readonly property string v: raw.axis==="Z" ? "Y" : "Z"
    readonly property bool small: height<680
    property int tab: 0
    readonly property bool manual: shop.state.site==="manual"
    readonly property var sites: ["manual","mechspace","roberts"]
    onTabChanged: scroll.contentItem.contentY=0
    onManualChanged: if (manual && tab===2) tab=0
    function choose(site) {
        shop.setWorkshop(site)
        tab=shop.state.site===site ? (manual ? 0 : 2) : 1
        scroll.contentItem.contentY=0
    }
    WorkshopCompare { id: compare; shop: panel.shop; onUseSite: site => panel.choose(site) }

    radius: 10; color: "#FFFFFF"; border.color: "#D4E1E7"

    component Caption: Label {
        Layout.fillWidth: true; font.pixelSize: 12; color: "#4C687E"
        wrapMode: Text.Wrap; lineHeight: 1.2
    }
    component SectionTitle: Label {
        Layout.fillWidth: true; font.pixelSize: 12; color: "#345C74"
        font.weight: Font.DemiBold; font.letterSpacing: .55
    }
    component Entry: RowLayout {
        id: row
        required property string title
        required property string keyName
        property string hint: ""
        spacing: 6; Layout.fillWidth: true
        Label {
            Layout.fillWidth: true; text: row.title; color: "#304E61"; font.pixelSize: 13
            wrapMode: Text.Wrap
        }
        ShopField {
            shop: panel.shop; field: row.keyName; placeholderText: row.hint
            Accessible.name: row.title+" in millimetres"
            Layout.preferredWidth: panel.width<310 ? 88 : 100
        }
    }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: panel.small ? 14 : 17
        spacing: panel.small ? 9 : 13
        RowLayout {
            Layout.fillWidth: true
            Label { text: "Workshop"; color: "#112F43"; font.pixelSize: 19; font.weight: Font.DemiBold; Layout.fillWidth: true }
            SmallButton { text: "Compare sites"; objectName: "compareSites"; onClicked: compare.open() }
        }
        Choices {
            Layout.fillWidth: true; objectName: "site"
            options: ["Custom","MechSpace","Roberts G13"]
            current: panel.sites.indexOf(panel.shop.state.site)
            onChosen: i => panel.choose(panel.sites[i])
        }
        Choices {
            Layout.fillWidth: true; objectName: "route"
            options: ["Mill","Turn","Turn + mill"]
            current: ["mill","turn","turn_mill"].indexOf(panel.raw.process)
            onChosen: i => panel.shop.edit("process",["mill","turn","turn_mill"][i])
        }
        RowLayout {
            Layout.fillWidth: true
            Label { Layout.fillWidth: true; color: "#304E61"; text: panel.mill ? "Setup axis" : "Spindle axis"; font.pixelSize: 13 }
            Choices {
                objectName: "setupAxis"; Layout.preferredWidth: 138
                options: ["X","Y","Z"]; current: options.indexOf(panel.raw.axis)
                onChosen: i => panel.shop.edit("axis",options[i])
            }
        }
        Caption {
            text: panel.mill ? "Rectangular stock. Length follows "+panel.raw.axis+"." :
                  panel.turn ? "Round stock on a conventional lathe." : "Round stock with a second setup for milling."
        }
        Choices {
            objectName: "limits"; Layout.fillWidth: true; current: panel.tab
            options: panel.manual ? ["Blank","Machine limits"] : ["Blank","Limits","Workshop"]; onChosen: i => panel.tab=i
        }
        ScrollView {
            id: scroll
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true
            contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ScrollBar.vertical: ScrollBar { active: true }
            ColumnLayout {
                width: scroll.availableWidth-6; spacing: panel.small ? 7 : 10
                ColumnLayout {
                    visible: panel.tab===0; Layout.fillWidth: true; spacing: panel.small ? 7 : 10
                    Choices {
                        objectName: "stockForm"; Layout.fillWidth: true
                        visible: !!panel.tube.eligible || panel.hollow
                        options: ["Solid bar","Tube"]; current: panel.hollow ? 1 : 0
                        onChosen: i => panel.shop.featureEdit(0,"stock_mode",i ? "tube" : "solid")
                    }
                    ColumnLayout {
                        visible: panel.hollow; Layout.fillWidth: true; spacing: 7
                        FeatureField { shop: panel.shop; title: "Tube ID / mm"; field: "tube_id"; hint: "Enter ID" }
                        FeatureField { shop: panel.shop; title: "Bore allowance / side"; field: "inside_allowance" }
                        Caption {
                            text: panel.tube.summary || ""
                            color: panel.shop.state.result.status==="blocked" ? "#9D3420" : "#00685D"
                            font.weight: Font.DemiBold
                        }
                    }
                    SectionTitle { text: "ALLOWANCES   /   mm" }
                    Entry { title: panel.mill ? "Per side" : "Radial"; keyName: "allowance" }
                    Entry { title: "Per end"; keyName: "end" }
                    Entry { title: "Extra for holding"; keyName: "grip" }
                    Caption { text: "Editable examples. Extra length applies once at the −"+panel.raw.axis+" end." }
                    SectionTitle { text: "AVAILABLE BLANK   /   mm"; Layout.topMargin: 5 }
                    Entry { visible: panel.mill; title: "Width  ·  "+panel.u; keyName: "stock_u"; hint: "Auto" }
                    Entry { visible: panel.mill; title: "Height  ·  "+panel.v; keyName: "stock_v"; hint: "Auto" }
                    Entry { visible: !panel.mill; title: "Diameter"; keyName: "stock_diameter"; hint: "Auto" }
                    Entry { title: "Length  ·  "+panel.raw.axis; keyName: "stock_length"; hint: "Auto" }
                    Caption { text: "Leave a field blank to use its calculated minimum. Enter a size to test actual stock." }
                }
                ColumnLayout {
                    visible: panel.tab===1; Layout.fillWidth: true; spacing: panel.small ? 7 : 10
                    SectionTitle { text: "USABLE ENVELOPE   /   mm" }
                    Entry { visible: !panel.turn; title: "Mill width  ·  "+panel.u; keyName: "limit_u"; hint: "Unknown" }
                    Entry { visible: !panel.turn; title: "Mill height  ·  "+panel.v; keyName: "limit_v"; hint: "Unknown" }
                    Entry { visible: !panel.mill; title: "Lathe diameter"; keyName: "limit_diameter"; hint: "Unknown" }
                    Entry { title: "Length  ·  "+panel.raw.axis; keyName: "limit_length"; hint: "Unknown" }
                    Caption {
                        text: "Allow for fixtures and tool clearances."+
                              (!panel.mill && !panel.turn ? " Use the shorter working length of the two machines." : "")
                    }
                    SectionTitle { text: "BORING & DRILLING   /   mm"; Layout.topMargin: 5 }
                    Entry { title: "One-side reach"; keyName: "limit_reach"; hint: "Unknown" }
                    Entry { title: "Largest drill Ø"; keyName: "limit_tool_diameter"; hint: "Unknown" }
                    Caption { text: panel.manual ? "Limits apply to the selected solid. Confirm tool access and holding with the workshop."
                                  : "Usable limits for "+panel.shop.state.setup.name+" only. Confirm the current fixture and tools." }
                    SmallButton {
                        visible: !panel.manual; Layout.fillWidth: true; text: "Machine and job checks"
                        onClicked: panel.tab=2
                    }
                }
                WorkshopInputs {
                    visible: panel.tab===2 && !panel.manual
                    Layout.fillWidth: true; shop: panel.shop
                    onOpenLimits: panel.tab=1
                }
            }
        }
    }
}
