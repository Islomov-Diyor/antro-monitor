import os
import shutil
import subprocess
import hashlib
from datetime import datetime
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings

class Command(BaseCommand):
    help = "Creates a secure, timestamped backup of the database (SQLite or PostgreSQL)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--dest',
            type=str,
            default=str(settings.BASE_DIR / 'backups'),
            help='Directory to store database backups.'
        )

    def handle(self, *args, **options):
        dest_dir = Path(options['dest'])
        dest_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        db_conf = settings.DATABASES['default']
        engine = db_conf['ENGINE']

        self.stdout.write(f"Starting database backup ({engine})...")

        if 'sqlite3' in engine:
            db_path = Path(db_conf['NAME'])
            backup_filename = f"anthro_backup_{timestamp}.sqlite3"
            backup_dest = dest_dir / backup_filename

            if db_path.exists() and not ('memory' in str(db_path)):
                shutil.copy2(db_path, backup_dest)
            else:
                # Handle in-memory or active connection dump
                from django.db import connection
                import sqlite3
                b_conn = sqlite3.connect(backup_dest)
                connection.connection.backup(b_conn)
                b_conn.close()

            # Compute SHA-256 hash
            sha256 = hashlib.sha256(backup_dest.read_bytes()).hexdigest()
            size_kb = round(backup_dest.stat().st_size / 1024, 2)

            self.stdout.write(self.style.SUCCESS(
                f"\n=== ZAXIRA NUSXASI MUVAFFAQIYATLI YARATILDI ===\n"
                f"Fayl: {backup_dest.resolve()}\n"
                f"Hajmi: {size_kb} KB\n"
                f"SHA-256 xesh: {sha256}\n"
                f"Vaqt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            ))

        elif 'postgresql' in engine:
            backup_filename = f"anthro_backup_{timestamp}.sql"
            backup_dest = dest_dir / backup_filename
            
            db_name = db_conf['NAME']
            db_user = db_conf.get('USER', 'anthro_user')
            db_host = db_conf.get('HOST', 'localhost')
            db_port = str(db_conf.get('PORT', '5432'))
            
            env = os.environ.copy()
            if db_conf.get('PASSWORD'):
                env['PGPASSWORD'] = db_conf['PASSWORD']

            cmd = [
                'pg_dump',
                '-h', db_host,
                '-p', db_port,
                '-U', db_user,
                '-d', db_name,
                '-f', str(backup_dest)
            ]

            try:
                subprocess.run(cmd, env=env, check=True)
                self.stdout.write(self.style.SUCCESS(f"PostgreSQL zaxirasi saqlandi: {backup_dest}"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"pg_dump xatoligi: {e}"))
