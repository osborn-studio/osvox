import Foundation

enum ChatLayoutMetrics {
    static let leftSidebarExpandedWidth: CGFloat = 248
    static let inspectorExpandedWidth: CGFloat = 280
    static let conversationMinWidth: CGFloat = 568
    static let conversationToolbarHeight: CGFloat = 46
    static let conversationContentMaxWidth: CGFloat = 568
    static let conversationContentHorizontalInset: CGFloat = 8
    static let messageOppositeSideMinGap: CGFloat = 8
    static let messageBubbleHorizontalPadding: CGFloat = 8
    static let inputFontSize: CGFloat = 15
    static let messageFontSize: CGFloat = 15
    static let metadataFontSize: CGFloat = 11
    static let sidebarToggleButtonSize: CGFloat = 32
    static let scrollContentTrailingInset: CGFloat = 0
    static let scrollToBottomButtonSize: CGFloat = 36
    static let inputMinHeight: CGFloat = 46
    static let inputMaxHeight: CGFloat = 176
    static let inputLineHeight: CGFloat = 18

    static var inputMaxVisibleLines: Int {
        Int(inputMaxHeight / inputLineHeight)
    }
}
