pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: pane
    required property var shop
    required property bool small
    readonly property var work: shop.state
    readonly property var plan: work.result.access || ({})
    readonly property var rows: plan.rows || []
    readonly property var row: rows[index] || ({})
    readonly property var input: row.raw || ({})
    readonly property var sweep: row.sweep || ({})
    readonly property var selected: row.number ? ((work.result.features || [])[index] || ({})) : ({})
    readonly property string token: work.token
    readonly property bool conflict: !!row.error || !!row.blockers?.length
    readonly property bool enabledAxis: !!row.directions?.length
    readonly property string accent: conflict ? "#A33125" : sweep.state==="clear" ? "#006E61" : "#805000"
    property int index: 0
    property int tab: 0
    onTokenChanged: { index=0; tab=0 }
    onIndexChanged: scroll.contentItem.contentY=0
    onTabChanged: scroll.contentItem.contentY=0
    onRowsChanged: if (index>=rows.length) index=0
    spacing: small ? 7 : 10
    function edit(field,value) {
        if (row.number) shop.accessEdit(row.number,field,value)
    }
    function mm(v) { return v==null ? "—" : Number(v.toFixed(4)).toString() }
    component Note: Label {
        Layout.fillWidth: true; textFormat: Text.PlainText; font.pixelSize: 13
        color: "#3E5E74"; wrapMode: Text.Wrap; lineHeight: 1.1
    }
    component Heading: Note { font.weight: Font.DemiBold; color: "#163B52" }
    component Bar: Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#DDE7EC" }
    component Value: TextField {
        id: field
        required property string keyName
        required property string caption
        objectName: "access-"+keyName; Accessible.name: caption
        text: pane.input[keyName] || ""
        onTextEdited: pane.edit(keyName,text)
        selectByMouse: true; maximumLength: 80
        implicitHeight: 31; Layout.preferredWidth: 78; Layout.minimumWidth: 50
        horizontalAlignment: Text.AlignRight
        font.pixelSize: 13; color: "#075C8C"; placeholderTextColor: "#557183"
        leftPadding: 7; rightPadding: 7; placeholderText: "—"
        background: Rectangle {
            radius: 5; color: field.activeFocus ? "white" : "#F1F7FB"
            border.color: field.activeFocus ? "#00877B" : "#CEDFEA"
        }
    }
    component Dimension: RowLayout {
        id: dim
        required property string title
        required property string keyName
        Layout.fillWidth: true
        Note { text: dim.title }
        Value { keyName: dim.keyName; caption: dim.title }
    }
    component Bounds: RowLayout {
        id: bound
        required property string axis
        Layout.fillWidth: true; spacing: 6
        Heading { text: bound.axis; Layout.fillWidth: false; Layout.preferredWidth: 24 }
        Value { Layout.fillWidth: true; keyName: bound.axis.toLowerCase()+"min"; caption: bound.axis+" minimum" }
        Value { Layout.fillWidth: true; keyName: bound.axis.toLowerCase()+"max"; caption: bound.axis+" maximum" }
    }
    Note {
        visible: !pane.rows.length
        text: "No full bore walls to probe. Inspect profiles, grooves, pockets and fixture access separately."
    }
    RowLayout {
        visible: pane.rows.length>0; spacing: 6
        ComboBox {
            id: picker
            objectName: "accessBore"; Accessible.name: "Choose bore for access"
            Layout.fillWidth: true; Layout.minimumWidth: 65; Layout.preferredWidth: 1
            implicitHeight: 33; font.pixelSize: 13; font.weight: Font.DemiBold
            model: pane.rows.map(r=>r.id+"    Ø"+pane.mm(r.diameter_mm)+" × "+pane.mm(r.length_mm)+" mm    "+r.axis)
            currentIndex: pane.index
            onActivated: i => pane.index=i
            background: Rectangle { radius: 5; color: "#EEF5FA"; border.color: "#CADDE8" }
        }
        SmallButton {
            text: "‹"; objectName: "prevBore"; implicitWidth: 30; enabled: pane.index>0
            Accessible.name: "Previous bore"; onClicked: pane.index--
        }
        SmallButton {
            text: "›"; objectName: "nextBore"; implicitWidth: 30; enabled: pane.index+1<pane.rows.length
            Accessible.name: "Next bore"; onClicked: pane.index++
        }
    }
    ScrollView {
        id: scroll
        Layout.fillWidth: true; Layout.fillHeight: true; clip: true
        contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ScrollBar.vertical: ScrollBar { active: true }
        ColumnLayout {
            width: scroll.availableWidth-8; spacing: pane.small ? 8 : 11
            ColumnLayout {
                visible: pane.enabledAxis
                Layout.fillWidth: true; spacing: 7
                RowLayout {
                    Heading { text: "Nominal entry   /   depth from outer plane"; font.pixelSize: 12 }
                }
                RowLayout {
                    Layout.fillWidth: true; spacing: 7
                    Repeater {
                        model: pane.row.directions || []
                        Button {
                            id: side
                            required property var modelData
                            objectName: "approach"+modelData.side
                            readonly property bool chosen: pane.row.suggested===modelData.side
                            readonly property color ink: modelData.label==="open" ? "#006D60" :
                                                         modelData.label==="unknown" ? "#885009" : "#A63825"
                            Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 56
                            Accessible.name: modelData.side+" "+modelData.label
                            Accessible.checkable: true; Accessible.checked: chosen
                            onClicked: pane.edit("entry", modelData.side)
                            ToolTip.text: modelData.detail; ToolTip.visible: hovered; ToolTip.delay: 350
                            background: Rectangle {
                                radius: 6; color: Qt.alpha(side.ink,side.chosen ? .085 : .025)
                                border.width: side.chosen ? 2 : 1; border.color: side.chosen || side.hovered ? side.ink : "#CCDCE6"
                            }
                            contentItem: Column {
                                spacing: 2
                                Label {
                                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                                    text: side.modelData.side+"   "+side.modelData.label
                                    color: side.ink; font.weight: Font.DemiBold; font.pixelSize: 13
                                }
                                Label {
                                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                                    text: pane.mm(side.modelData.depth_mm)+" mm"; color: "#3C5B71"; font.pixelSize: 12
                                }
                            }
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true; spacing: 5
                    SmallButton {
                        text: "Trial tool"; objectName: "trialTool"; Layout.fillWidth: true
                        hint: "Fill editable example dimensions for this bore"
                        onClicked: { pane.edit("trial",""); pane.tab=1 }
                    }
                    SmallButton {
                        text: "Reset"; objectName: "resetAccess"
                        hint: "Clear this bore trial and restore automatic entry"
                        onClicked: { pane.edit("reset",""); pane.tab=0 }
                    }
                    SmallButton {
                        text: "Run sweep"; primary: true; objectName: "runSweep"; Layout.fillWidth: true
                        enabled: !!pane.row.ready && !pane.work.busy
                        onClicked: { pane.tab=0; scroll.contentItem.contentY=0; pane.shop.checkAccess(pane.row.number) }
                    }
                }
            }
            Rectangle {
                Layout.fillWidth: true; visible: !!pane.row.number; radius: 6
                color: Qt.alpha(pane.accent,.065); implicitHeight: outcome.implicitHeight+18
                ColumnLayout {
                    id: outcome; x: 10; y: 9; width: parent.width-20; spacing: 4
                    Heading {
                        objectName: "sweepResult"; color: pane.accent
                        text: pane.row.error ? "Check dimensions" : pane.sweep.state==="conflict" ? "Interference detected" :
                              pane.conflict ? "Entry conflict" : pane.sweep.state==="clear" ? "No overlap detected" :
                              pane.sweep.state==="unknown" ? "Contact or unresolved geometry" :
                              pane.enabledAxis ? (pane.row.ready ? "Ready to test" : "Tool sweep pending") : "Manual review"
                    }
                    Note {
                        font.pixelSize: 12
                        text: pane.row.error || pane.row.detail || "Use Trial tool or enter dimensions. The entry test uses the nominal bore only."
                    }
                }
            }
            Choices {
                visible: pane.enabledAxis; objectName: "accessPage"; Layout.fillWidth: true
                options: ["Setup","Tool","Fixture"]; current: pane.tab; onChosen: i=>pane.tab=i
            }
            ColumnLayout {
                visible: pane.tab===0 || !pane.enabledAxis; Layout.fillWidth: true; spacing: 8
                Heading { text: "Geometric directions   /   "+(pane.plan.count || 0) }
                Repeater {
                    model: pane.plan.groups || []
                    RowLayout {
                        id: grouping
                        required property var modelData
                        spacing: 12; Layout.fillWidth: true
                        Heading { text: grouping.modelData.side; color: "#007569"; Layout.preferredWidth: 26; Layout.fillWidth: false }
                        Note { text: grouping.modelData.ids.join("   ·   ") }
                    }
                }
                Note { visible: !!pane.plan.unresolved; text: "Unassigned bores   /   "+(pane.plan.unresolved || 0)+". Review access." }
                Note { text: pane.plan.holding || "" }
                Note { text: "Bores and external recesses only. Direction groups exclude fixture and holder constraints."; font.pixelSize: 12 }
                Bar { visible: !!pane.sweep.state }
                Heading { visible: !!pane.sweep.state; text: "Swept components   /   overlap in mm³" }
                Repeater {
                    model: pane.sweep.checks || []
                    RowLayout {
                        id: test
                        required property var modelData
                        Layout.fillWidth: true
                        Note { text: test.modelData.component+"  /  "+test.modelData.target }
                        Label {
                            font.weight: Font.DemiBold; font.pixelSize: 12
                            text: test.modelData.state==="conflict" ? test.modelData.volume_mm3.toPrecision(5) :
                                  test.modelData.state==="clear" ? "No overlap" : "Review"
                            color: test.modelData.state==="conflict" ? "#A33125" : test.modelData.state==="clear" ? "#007569" : "#885009"
                        }
                    }
                }
            }
            ColumnLayout {
                visible: pane.tab===1 && pane.enabledAxis; Layout.fillWidth: true; spacing: 6
                Heading { text: "Tool assembly   /   mm" }
                Value {
                    Layout.fillWidth: true; caption: "Tool reference"; keyName: "reference"
                    placeholderText: "Tool ID or evidence"; horizontalAlignment: Text.AlignLeft
                }
                Dimension { title: "Cutting Ø"; keyName: "diameter" }
                Dimension { title: "Flute length"; keyName: "flute" }
                Dimension { title: "Shank Ø"; keyName: "shank" }
                Dimension { title: "Projection to holder"; keyName: "projection" }
                Dimension { title: "Holder Ø"; keyName: "holder" }
                Dimension { title: "Holder length"; keyName: "holder_length" }
                Note { text: "Trial values are illustrative. Use the actual assembly dimensions for this bore, workshop, route and axis." }
            }
            ColumnLayout {
                visible: pane.tab===2 && pane.enabledAxis; Layout.fillWidth: true; spacing: 8
                Heading { text: "Workholding envelope" }
                Choices {
                    Layout.fillWidth: true; objectName: "fixtureMode"
                    options: ["No fixture","Clamp box"]; current: pane.input.fixture==="box" ? 1 : 0
                    onChosen: i=>pane.edit("fixture",i ? "box" : "off")
                }
                ColumnLayout {
                    visible: pane.input.fixture==="box"; Layout.fillWidth: true; spacing: 7
                    Note { text: "STEP coordinates   /   minimum and maximum in mm" }
                    Bounds { axis: "X" }
                    Bounds { axis: "Y" }
                    Bounds { axis: "Z" }
                }
                Note { text: "One fixed box per bore trial. Replace example coordinates with measured limits. The box stays fixed when the entry changes." }
            }
            Bar {}
            Note {
                font.pixelSize: 12
                text: "Straight pass to the far end of the wall on the finished solid. Check stock, breakout, clearance, toolpath and machine separately."
            }
        }
    }
}
