"""Use cases: one class per area. A service gets the database connection and the logged-in
user, checks the request with the domain rules, uses the repositories, and commits."""

from myguro.services.accounts import AccountService
from myguro.services.activities import ActivityService
from myguro.services.assignments import AssignmentService
from myguro.services.attendance import AttendanceService
from myguro.services.backups import BackupService
from myguro.services.auth import AuthService, LoginThrottle
from myguro.services.ai_check import AiCheckService
from myguro.services.chat import ChatService
from myguro.services.check_by_question import CheckByQuestionService
from myguro.services.classes import ClassService
from myguro.services.dashboard import DashboardService
from myguro.services.feedback import FeedbackService
from myguro.services.games import GameService
from myguro.services.gradebook import GradebookService
from myguro.services.holidays import HolidayService
from myguro.services.school_events import SchoolEventService
from myguro.services.log import LogService
from myguro.services.notifications import NotificationService
from myguro.services.recovery import RecoveryService
from myguro.services.results import ResultsService
from myguro.services.schedule import ScheduleService
from myguro.services.schedule_word import ScheduleWordService
from myguro.services.school_years import SchoolYearService
from myguro.services.settings import SettingsService
from myguro.services.student_records import StudentRecordService
from myguro.services.student_work import StudentWorkService
from myguro.services.terms import TermService
from myguro.services.time_clock import TimeClockService

__all__ = ["AccountService", "ActivityService", "AiCheckService", "AssignmentService", "AttendanceService", "AuthService", "BackupService", "ChatService", "CheckByQuestionService", "ClassService",
           "DashboardService", "FeedbackService", "GameService", "GradebookService", "HolidayService", "LoginThrottle", "LogService", "NotificationService", "RecoveryService", "ResultsService", "ScheduleService", "ScheduleWordService", "SchoolEventService", "SchoolYearService", "SettingsService", "StudentRecordService", "StudentWorkService", "TermService", "TimeClockService"]
