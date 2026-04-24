import logging
from django.conf import settings
from django.core.management.base import BaseCommand
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from django_apscheduler.jobstores import DjangoJobStore
from django_apscheduler.models import DjangoJobExecution
from django_apscheduler import util

from NewPortal.tasks import send_weekly_newsletter, delete_old_job_executions

logger = logging.getLogger(__name__)


@util.close_old_connections
def delete_old_job_executions_wrapper():
    """Обёртка для удаления старых записей о выполненных задачах"""
    delete_old_job_executions()


class Command(BaseCommand):
    help = "Запускает планировщик APScheduler для еженедельных рассылок"

    def handle(self, *args, **options):
        scheduler = BlockingScheduler(timezone=settings.TIME_ZONE)

        scheduler.add_jobstore(DjangoJobStore(), "default")


        scheduler.add_job(
            send_weekly_newsletter,
            trigger=CronTrigger(day_of_week="mon", hour="9", minute="0"),
            id="send_weekly_newsletter",
            max_instances=1,
            replace_existing=True,
        )
        logger.info("Добавлена задача 'send_weekly_newsletter' (каждый понедельник в 9:00)")

        
        scheduler.add_job(
            delete_old_job_executions_wrapper,
            trigger=CronTrigger(day_of_week="mon", hour="00", minute="00"),
            id="delete_old_job_executions",
            max_instances=1,
            replace_existing=True,
        )
        logger.info("Добавлена задача 'delete_old_job_executions' (раз в неделю)")

        try:
            logger.info("Запуск планировщика...")
            scheduler.start()
        except KeyboardInterrupt:
            logger.info("Остановка планировщика...")
            scheduler.shutdown()
            logger.info("Планировщик успешно остановлен!")