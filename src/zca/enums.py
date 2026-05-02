from __future__ import annotations

from enum import Enum, IntEnum


class ThreadType(IntEnum):
    User = 0
    Group = 1


class DestType(IntEnum):
    Group = 1
    User = 3
    Page = 5


class Gender(IntEnum):
    Male = 0
    Female = 1


class AvatarSize(IntEnum):
    Small = 120
    Large = 240


class BoardType(IntEnum):
    Note = 1
    PinnedMessage = 2
    Poll = 3


class GroupTopicType(IntEnum):
    Note = 0
    Message = 2
    Poll = 3


class GroupType(IntEnum):
    Group = 1
    Community = 2


class ReminderRepeatMode(IntEnum):
    None_ = 0
    Daily = 1
    Weekly = 2
    Monthly = 3


class AutoReplyScope(IntEnum):
    Everyone = 0
    Stranger = 1
    SpecificFriends = 2
    FriendsExcept = 3


class BusinessCategory(IntEnum):
    Other = 0
    RealEstate = 1
    TechnologyAndDevices = 2
    TravelAndHospitality = 3
    EducationAndTraining = 4
    ShoppingAndRetail = 5
    CosmeticsAndBeauty = 6
    RestaurantAndCafe = 7
    AutoAndMotorbike = 8
    FashionAndApparel = 9
    FoodAndBeverage = 10
    MediaAndEntertainment = 11
    InternalCommunications = 12
    Transportation = 13
    Telecommunications = 14


class FriendEventType(IntEnum):
    ADD = 0
    REMOVE = 1
    REQUEST = 2
    UNDO_REQUEST = 3
    REJECT_REQUEST = 4
    SEEN_FRIEND_REQUEST = 5
    BLOCK = 6
    UNBLOCK = 7
    BLOCK_CALL = 8
    UNBLOCK_CALL = 9
    PIN_UNPIN = 10
    PIN_CREATE = 11
    UNKNOWN = 12


class GroupEventType(str, Enum):
    JOIN_REQUEST = "join_request"
    JOIN = "join"
    LEAVE = "leave"
    REMOVE_MEMBER = "remove_member"
    BLOCK_MEMBER = "block_member"
    UPDATE_SETTING = "update_setting"
    UPDATE = "update"
    NEW_LINK = "new_link"
    ADD_ADMIN = "add_admin"
    REMOVE_ADMIN = "remove_admin"
    NEW_PIN_TOPIC = "new_pin_topic"
    UPDATE_PIN_TOPIC = "update_pin_topic"
    REORDER_PIN_TOPIC = "reorder_pin_topic"
    UPDATE_BOARD = "update_board"
    REMOVE_BOARD = "remove_board"
    UPDATE_TOPIC = "update_topic"
    UNPIN_TOPIC = "unpin_topic"
    REMOVE_TOPIC = "remove_topic"
    ACCEPT_REMIND = "accept_remind"
    REJECT_REMIND = "reject_remind"
    REMIND_TOPIC = "remind_topic"
    UPDATE_AVATAR = "update_avatar"
    UNKNOWN = "unknown"


class Reactions(str, Enum):
    HEART = "/-heart"
    LIKE = "/-strong"
    HAHA = ":>"
    WOW = ":o"
    CRY = ":-(("
    ANGRY = ":-h"
    KISS = ":-*"
    TEARS_OF_JOY = ":')"
    SHIT = "/-shit"
    ROSE = "/-rose"
    BROKEN_HEART = "/-break"
    DISLIKE = "/-weak"
    LOVE = ";xx"
    CONFUSED = ";-/"
    WINK = ";-)"
    FADE = "/-fade"
    SUN = "/-li"
    BIRTHDAY = "/-bd"
    BOMB = "/-bome"
    OK = "/-ok"
    PEACE = "/-v"
    THANKS = "/-thanks"
    PUNCH = "/-punch"
    SHARE = "/-share"
    PRAY = "_()_"
    NO = "/-no"
    BAD = "/-bad"
    LOVE_YOU = "/-loveu"
    SAD = "--b"
    VERY_SAD = ":(("
    COOL = "x-)"
    NERD = "8-)"
    BIG_SMILE = ";-d"
    SUNGLASSES = "b-)"
    NEUTRAL = ":--|"
    SAD_FACE = "p-("
    BYE = ":-bye"
    SLEEPY = "|-)"
    WIPE = ":wipe"
    DIG = ":-dig"
    ANGUISH = "&-("
    HANDCLAP = ":handclap"
    ANGRY_FACE = ">-|"
    F_CHAIR = ":-f"
    L_CHAIR = ":-l"
    R_CHAIR = ":-r"
    SILENT = ";-x"
    SURPRISE = ":-o"
    BEER = "/-beer"
    NONE = ""


class CloseReason(IntEnum):
    ManualClosure = 1000
    AbnormalClosure = 1006
    DuplicateConnection = 3000
    KickConnection = 3003


class LoginQRCallbackEventType(IntEnum):
    QRCodeGenerated = 0
    QRCodeExpired = 1
    QRCodeScanned = 2
    QRCodeDeclined = 3
    GotLoginInfo = 4


class TextStyle(str, Enum):
    Bold = "b"
    Italic = "i"
    Underline = "u"
    StrikeThrough = "s"
    Red = "c_db342e"
    Orange = "c_f27806"
    Yellow = "c_f7b503"
    Green = "c_15a85f"
    Small = "f_13"
    Big = "f_18"
    UnorderedList = "lst_1"
    OrderedList = "lst_2"
    Indent = "ind_$"


class Urgency(IntEnum):
    Default = 0
    Important = 1
    Urgent = 2


class MuteDuration(Enum):
    ONE_HOUR = 3600
    FOUR_HOURS = 14400
    FOREVER = -1
    UNTIL_8AM = "until8AM"


class MuteAction(IntEnum):
    MUTE = 1
    UNMUTE = 3


class ChatTTL(IntEnum):
    NO_DELETE = 0
    ONE_DAY = 86400000
    SEVEN_DAYS = 604800000
    FOURTEEN_DAYS = 1209600000


class UpdateLangAvailableLanguages(str, Enum):
    VI = "VI"
    EN = "EN"


class UpdateSettingsType(str, Enum):
    ViewBirthday = "view_birthday"
    ShowOnlineStatus = "show_online_status"
    DisplaySeenStatus = "display_seen_status"
    ReceiveMessage = "receive_message"
    AcceptCall = "accept_stranger_call"
    AddFriendViaPhone = "add_friend_via_phone"
    AddFriendViaQR = "add_friend_via_qr"
    AddFriendViaGroup = "add_friend_via_group"
    AddFriendViaContact = "add_friend_via_contact"
    DisplayOnRecommendFriend = "display_on_recommend_friend"
    ArchivedChat = "archivedChatStatus"
    QuickMessage = "quickMessageStatus"


class ReportReason(IntEnum):
    Sensitive = 1
    Annoy = 2
    Fraud = 3
    Other = 0


class ReviewPendingMemberRequestStatus(IntEnum):
    SUCCESS = 0
    NOT_IN_PENDING_LIST = 170
    ALREADY_IN_GROUP = 178
    INSUFFICIENT_PERMISSION = 166


class FriendRecommendationsType(IntEnum):
    RecommendedFriend = 1
    ReceivedFriendRequest = 2


class BinBankCard(IntEnum):
    ABBank = 970425
    ACB = 970416
    Agribank = 970405
    BIDV = 970418
    BVBank = 970454
    BacA_Bank = 970409
    BaoViet_Bank = 970438
    CAKE = 546034
    CB_Bank = 970444
    CIMB_Bank = 422589
    Coop_Bank = 970446
    DBS_Bank = 796500
    DongA_Bank = 970406
    Eximbank = 970431
    GPBank = 970408
    HDBank = 970437
    HongLeong_Bank = 970442
    HSBC = 458761
    IBK_HCM = 970456
    IBK_HN = 970455
    Indovina_Bank = 970434
    KienLongBank = 970452
    LienVietPostBank = 970449
    MB = 970422
    MSB = 970426
    NamABank = 970428
    NCB = 970419
    Nonghyup = 801011
    OCB = 970448
    OceanBank = 970414
    PGBank = 970430
    PublicBank = 970439
    PVcomBank = 970412
    Sacombank = 970403
    SaigonBank = 970400
    SCB = 970429
    SeABank = 970440
    SHB = 970443
    ShinhanBank = 970424
    Techcombank = 970407
    Timo = 963388
    TPBank = 970423
    UOB = 970458
    VIB = 970441
    VietABank = 970427
    VietBank = 970433
    VietCapitalBank = 970454
    Vietcombank = 970436
    VietinBank = 970415
    VPBank = 970432
    VRB = 970421
    Woori = 970457
