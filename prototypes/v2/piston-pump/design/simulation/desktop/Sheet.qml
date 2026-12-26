pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

Rectangle {
    id: sheet
    required property var design
    readonly property var draft: design.state
    property int tab: 0
    readonly property bool calculated: tab===1
    readonly property bool partsTab: tab===2
    onPartsTabChanged: if (partsTab && !design.selection) design.selectPart(1)
    signal selected(string group)
    readonly property bool compact: width<905
    color: "white"; border.color: "#D3E0E7"; radius: 10
    FileDialog {
        id: createBook; title: "Create linked PEAR workbook"
        fileMode: FileDialog.SaveFile; defaultSuffix: "xlsx"; nameFilters: ["Excel workbook (*.xlsx)"]
        onAccepted: sheet.design.create(selectedFile)
    }
    FileDialog {
        id: linkBook; title: "Link existing PEAR workbook"
        nameFilters: ["PEAR input workbook (*.xlsx)"]
        onAccepted: sheet.design.link(selectedFile)
    }
    Dialog {
        id: confirm; width: 510; implicitWidth: 510
        parent: Overlay.overlay; anchors.centerIn: parent; modal: true
        title: "Reload workbook inputs?"
        contentItem: Label { padding: 14; text: "The local draft will be replaced with the saved workbook values." }
        standardButtons: Dialog.Cancel | Dialog.Ok
        onAccepted: sheet.design.reload()
    }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 15; spacing: 11
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            Glyph { name: "sheet"; ink: "#007B71" }
            Label { text: "Input sheet"; font.pixelSize: 19; font.weight: Font.DemiBold; color: "#123448" }
            Item { Layout.fillWidth: true }
            SmallButton {
                visible: !sheet.draft.linked; text: "New XLSX"; enabled: !sheet.draft.error && !sheet.draft.dirty
                objectName: "newBook"; onClicked: createBook.open()
            }
            SmallButton {
                visible: !sheet.draft.linked; text: "Link XLSX"; enabled: !sheet.draft.dirty; primary: true
                objectName: "linkBook"; onClicked: linkBook.open()
            }
            SmallButton {
                visible: sheet.draft.linked; text: "Open file ↗"; hint: sheet.draft.filename
                onClicked: Qt.openUrlExternally(sheet.draft.url)
            }
            SmallButton {
                visible: sheet.draft.linked; text: "Reload"; objectName: "reloadBook"
                onClicked: { if(sheet.draft.dirty) confirm.open(); else sheet.design.reload() }
            }
            SmallButton { visible: sheet.draft.linked; text: "Unlink"; onClicked: sheet.design.unlink() }
        }
        RowLayout {
            Layout.fillWidth: true
            Choices {
                objectName: "sheetTab"
                options: ["Raw inputs", "Calculated", "Components"]
                current: sheet.tab; Layout.preferredWidth: 333
                onChosen: index => sheet.tab=index
            }
            Label {
                Layout.fillWidth: true; Layout.leftMargin: 8; wrapMode: Text.Wrap
                textFormat: Text.PlainText; font.pixelSize: 12
                color: sheet.draft.issue ? "#993412" : "#486678"
                text: sheet.draft.message || (sheet.partsTab ? "Enter signed deviations in mm. Blank pairs are unspecified." : sheet.calculated ? "Read-only values from the current draft." :
                      "Edit blue cells or use the parameter panel. Apply to save a new case.")
            }
        }
        PartsSheet {
            visible: sheet.partsTab; design: sheet.design
            Layout.fillWidth: true; Layout.fillHeight: true
        }
        Rectangle {
            visible: !sheet.partsTab
            Layout.fillWidth: true; Layout.fillHeight: true; border.color: "#CFDFE7"; radius: 5; clip: true
            color: "#F6F9FA"
            Rectangle {
                width: parent.width; height: 35; color: "#1B4055"
                RowLayout {
                    anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 16; spacing: 8
                    component Header: Label { color: "#F2FAFF"; font.pixelSize: 12; font.weight: Font.DemiBold }
                    Header { text: "#"; Layout.preferredWidth: 25 }
                    Header { text: "Group"; Layout.preferredWidth: 70 }
                    Header { text: "Parameter"; Layout.preferredWidth: sheet.compact ? 135 : 164 }
                    Header { text: "Unit"; Layout.preferredWidth: 50 }
                    Header { text: "Value"; Layout.preferredWidth: 157; horizontalAlignment: Text.AlignHCenter }
                    Header { text: "Definition"; Layout.fillWidth: true }
                }
            }
            ScrollView {
                id: grid
                anchors.fill: parent; anchors.topMargin: 35
                clip: true; contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                Column {
                    width: grid.availableWidth
                    Repeater {
                        model: sheet.calculated ? sheet.design.calculated : sheet.design.fields
                        Rectangle {
                            id: row
                            required property int index
                            required property var modelData
                            width: parent.width
                            height: Math.max(43,meaning.implicitHeight+12,parameter.implicitHeight+12)
                            color: index%2 ? "#F3F7FA" : "#FFFFFF"
                            Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: "#DBE5EB" }
                            RowLayout {
                                anchors.fill: parent; anchors.leftMargin: 10; anchors.rightMargin: 16; spacing: 8
                                Label { text: row.index+6; Layout.preferredWidth: 25; font.pixelSize: 12; color: "#6A8292" }
                                Label { text: row.modelData.group; Layout.preferredWidth: 70; font.pixelSize: 12; color: "#00776C"; font.weight: Font.DemiBold }
                                Label {
                                    id: parameter
                                    text: row.modelData.label; Layout.preferredWidth: sheet.compact ? 135 : 164
                                    wrapMode: Text.Wrap; font.pixelSize: 13; color: "#183A50"; font.weight: Font.Medium
                                }
                                Label { text: row.modelData.unit; Layout.preferredWidth: 50; font.pixelSize: 12; color: "#4E6979" }
                                InputCell {
                                    visible: !sheet.calculated
                                    prefix: "sheet-"; design: sheet.design; field: row.modelData
                                    Layout.preferredWidth: 157
                                    onFocused: {
                                        sheet.selected(row.modelData.group)
                                        const area=grid.contentItem
                                        if(row.y<area.contentY) area.contentY=row.y
                                        if(row.y+row.height>area.contentY+area.height) area.contentY=row.y+row.height-area.height
                                    }
                                }
                                Label {
                                    visible: sheet.calculated; font.pixelSize: 14; font.weight: Font.DemiBold
                                    Layout.preferredWidth: 157; color: "#006F65"
                                    horizontalAlignment: Text.AlignRight; rightPadding: 10
                                    text: !visible || sheet.draft.geometryError ? "—" : Number(sheet.draft.derived[row.modelData.key]).toFixed(6)
                                }
                                Label {
                                    id: meaning; text: row.modelData.note; Layout.fillWidth: true
                                    wrapMode: Text.Wrap; font.pixelSize: 12; color: "#445F71"
                                }
                            }
                        }
                    }
                }
            }
        }
        Label {
            Layout.fillWidth: true; font.pixelSize: 12; color: "#476678"
            textFormat: Text.PlainText; elide: Text.ElideMiddle
            text: sheet.partsTab ? "Components    ·    Both plates share nominal dimensions. Each part has its own material and limits." :
                  sheet.draft.linked ? "Linked   /   "+sheet.draft.filename+"    ·    Apply and sync writes back to the workbook." :
                  "Local draft    ·    "+sheet.design.fields.length+" inputs    /    "+sheet.design.calculated.length+" calculated    ·    New XLSX creates a linked workbook."
        }
    }
}
