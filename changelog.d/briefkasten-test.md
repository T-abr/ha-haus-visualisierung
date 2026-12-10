### Tests
- `test_post_ist_da` scheiterte in der CI: Der WebSocket-Client wurde vor dem Einrichten der Integration geöffnet, danach
  ließen sich `frontend`/`panel_custom` nicht mehr am HTTP-Router anmelden. Der Client öffnet jetzt erst nach dem Einrichten
  und meldet sich mit einem Token aus der gestellten Uhrzeit an (das Token des Fixtures gilt vor der echten Uhrzeit nicht).
