"""Data access: every SQL query lives in these classes. Each takes the database connection;
none of them commits (the service decides when the work is done)."""

from myguro.repositories.activities import ActivityRepository
from myguro.repositories.ai_check import AiCheckRepository
from myguro.repositories.assignments import AssignmentRepository
from myguro.repositories.attendance import AttendanceRepository
from myguro.repositories.chat import ChatRepository
from myguro.repositories.devices import DeviceRepository
from myguro.repositories.classes import ClassRepository
from myguro.repositories.feedback import FeedbackRepository
from myguro.repositories.games import GameRepository
from myguro.repositories.holidays import HolidayRepository
from myguro.repositories.notifications import NotificationRepository
from myguro.repositories.school_events import SchoolEventRepository
from myguro.repositories.log import LogRepository
from myguro.repositories.recovery import RecoveryRepository
from myguro.repositories.schedule import ScheduleRepository
from myguro.repositories.school_years import SchoolYearRepository
from myguro.repositories.settings import SettingsRepository
from myguro.repositories.submissions import SubmissionRepository
from myguro.repositories.terms import TermRepository
from myguro.repositories.time_clock import TimeClockRepository
from myguro.repositories.users import UserRepository

__all__ = ["ActivityRepository", "AiCheckRepository", "AssignmentRepository", "AttendanceRepository", "ChatRepository", "ClassRepository", "DeviceRepository", "FeedbackRepository", "GameRepository", "HolidayRepository", "LogRepository", "NotificationRepository", "RecoveryRepository", "ScheduleRepository", "SchoolEventRepository", "SchoolYearRepository",
           "SettingsRepository", "SubmissionRepository", "TermRepository", "TimeClockRepository", "UserRepository"]
