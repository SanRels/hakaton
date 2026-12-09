# Проверка службы на Omarchy

Sandbox заменяем своей Linux-машиной по решению команды. Если организаторы
выдают обязательную среду, нужно повторить демонстрацию там.
Здесь используем пользовательскую службу systemd: sudo не нужен.

Из корня проекта в обычном терминале:

```bash
bash scripts/install-service.sh
systemctl --user status telemetry.service
journalctl --user -u telemetry.service -n 40 --no-pager
```

Скрипт собирает программу, создаёт `~/.config/systemd/user/telemetry.service`,
подставляет настоящий путь и запускает обработку малого CSV. В журнале
появятся строки SUMMARY и ALERT. После успешного выполнения программа
завершается с кодом 0: `inactive (dead)` нормально. Автозапуск при входе
скрипт не включает.

Проверка восстановления:

```bash
bash scripts/check-restart.sh
```

Скрипт на 7 секунд задаёт путь к отсутствующему CSV. Программа сообщает ошибку
и выходит с кодом 1. `Restart=on-failure` запускает её снова через 2 секунды.
В журнале должны быть ошибка открытия и повторные запуски, а NRestarts > 0.
Скрипт сохраняет журнал в `evidence/restart-journal.txt`, число перезапусков
в `evidence/restarts.txt`, затем автоматически возвращает рабочий CSV.
Проверить обычный запуск после восстановления:

```bash
journalctl --user -u telemetry.service -n 40 --no-pager
```

Если выполнение прервано аварийно и настройка осталась, восстановить вручную:

```bash
rm -f ~/.config/systemd/user/telemetry.service.d/restart-demo.conf
systemctl --user daemon-reload
systemctl --user reset-failed telemetry.service
systemctl --user start telemetry.service
```

Повторная обработка: `systemctl --user start telemetry.service`.
Остановка: `systemctl --user stop telemetry.service`.
Снимки журнала и успешного запуска понадобятся для демонстрации.
