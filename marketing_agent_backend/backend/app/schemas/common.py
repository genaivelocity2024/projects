from enum import Enum


class ToolType(str, Enum):
    DAILY_ACTIVITY = "daily_activity_tool"
    DOC_READER = "doc_reader_tool"
    PERFORMANCE_ASSESSMENT = "performance_assessment_tool"
    EXTERNAL_CHATBOT = "external_chatbot_tool"
    RECORD_TOOL = "record_tool"
    DB_TOOL = "db_tool"


class SessionStatus(str, Enum):
    RECEIVED = "RECEIVED"
    PROCESSING = "PROCESSING"
    DONE = "DONE"
    ERROR = "ERROR"


class QueryMode(str, Enum):
    STANDALONE = "standalone"
    FOLLOW_UP = "follow_up"
