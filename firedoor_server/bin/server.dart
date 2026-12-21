import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:mcp_server/mcp_server.dart';

import 'serve_bundle.dart';

/// firedoor_server — a corridor fire door held open on a magnet in a school.
///
/// A fire door propped open lets smoke down the corridor the children are
/// walking out through. A release sent from a screen arrives late, or not at
/// all when the network is down in the fire. So the door controller itself
/// lets the door go the moment the alarm sounds or the fire panel goes quiet,
/// and refuses to hold it open again until both are back to normal. The
/// screen asks and shows the controller's own answers. The controller is
/// `../holder/holder`, a C stand-in — there is no hardware. The panel
/// buttons are stand-ins, labelled so.
void main(List<String> args) async {
  // Relative paths below are the server folder's, wherever the server is started from.
  Directory.current = File.fromUri(Platform.script).parent.parent;
  const config = McpServerConfig(
    name: 'Fire Door Hold',
    version: '1.0.0',
    capabilities: ServerCapabilities(
      tools: ToolsCapability(listChanged: true),
      resources: ResourcesCapability(listChanged: true, subscribe: true),
    ),
  );
  final server = McpServer.createServer(config);
  final school = FireDoorServer(server)..register();
  registerBundleUi(server, '../fire_door_hold.mbd');
  final transport = McpServer.createStdioTransport().get();
  server.connect(transport);
  await school.start('../holder/holder');
  // A stdio server lives as long as its client: when the client closes
  // the connection, the process ends with it.
  await transport.onClose;
  exit(0);
}

class FireDoorServer {
  FireDoorServer(this.server);

  final Server server;

  static const _uri = 'school://fire-door-b2';

  late Process _proc;
  Map? _last;
  final _log = <String>[];

  Future<void> start(String path) async {
    _proc = await Process.start(path, const []);
    _proc.stdout.transform(utf8.decoder).transform(const LineSplitter()).listen((line) {
      final m = jsonDecode(line) as Map;
      if (m.containsKey('event')) {
        _log.add('controller: ${m['event']}');
      } else {
        _last = m;
      }
      server.notifyResourceUpdated(_uri);
    });
  }

  Map<String, Object> state() {
    final m = _last;
    return {
      'status': m == null ? 'waiting for the controller' : m['held'] == true ? 'DOOR HELD OPEN' : 'door closed',
      'held': m?['held'] == true,
      'panel': m == null
          ? ''
          : m['panel'] != true
              ? 'fire panel: NO SIGNAL'
              : m['alarm'] == true
                  ? 'fire panel: ALARM'
                  : 'fire panel: normal',
      'log': [for (final l in _log) {'line': l}],
      'source': 'C stand-in door controller, magnet and panel line, no hardware',
    };
  }

  void register() {
    server.addResource(
      uri: _uri,
      name: 'Fire door B2',
      description: 'Door, fire panel and the controller log',
      mimeType: 'application/json',
      handler: (uri, params) async => ReadResourceResult(contents: [
        ResourceContentInfo(uri: _uri, mimeType: 'application/json', text: jsonEncode(state())),
      ]),
    );
    void command(String name, String description, String line) {
      server.addTool(
        name: name,
        description: description,
        inputSchema: const {'type': 'object', 'properties': {}},
        handler: (args) async {
          if (line.isNotEmpty) _proc.stdin.writeln(line);
          return CallToolResult(content: [TextContent(text: jsonEncode(state()))]);
        },
      );
    }

    command('door.state', 'The fire door, as the resource shows it', '');
    command('door.hold', 'Ask the controller to hold the door open', 'hold');
    command('door.release', 'Let the door close', 'release');
    command('door.alarm', 'Stand-in: the fire alarm sounds', 'alarm');
    command('door.reset', 'Stand-in: the fire alarm is reset', 'reset');
    command('door.lost', 'Stand-in: the fire panel line goes quiet', 'lost');
    command('door.back', 'Stand-in: the fire panel line is back', 'back');
  }
}
