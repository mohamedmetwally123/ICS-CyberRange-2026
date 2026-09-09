##! Local Zeek site policy for the ICS range.
##!
##! Loads the protocol analyzers relevant to the range (Modbus is the
##! one that matters most here — Zeek's built-in analyzer produces
##! modbus.log with function codes / addresses for every Modbus
##! request-response pair it sees) and switches all logs to
##! JSON-lines so Filebeat can ingest them without a TSV parser.

@load base/protocols/conn
@load base/protocols/modbus
@load base/protocols/dns
@load base/protocols/http
@load base/protocols/ssl
@load policy/tuning/json-logs.zeek
