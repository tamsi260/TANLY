"use strict";
var edaEsbuildExportName = (() => {
  var __defProp = Object.defineProperty;
  var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
  var __getOwnPropNames = Object.getOwnPropertyNames;
  var __hasOwnProp = Object.prototype.hasOwnProperty;
  var __export = (target, all) => {
    for (var name in all)
      __defProp(target, name, { get: all[name], enumerable: true });
  };
  var __copyProps = (to, from, except, desc) => {
    if (from && typeof from === "object" || typeof from === "function") {
      for (let key of __getOwnPropNames(from))
        if (!__hasOwnProp.call(to, key) && key !== except)
          __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
    }
    return to;
  };
  var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

  // src/index.ts
  var src_exports = {};
  __export(src_exports, {
    about: () => about,
    activate: () => activate,
    deactivate: () => deactivate,
    reconnect: () => reconnect,
    stopConnection: () => stopConnection,
    toggleAutoConnect: () => toggleAutoConnect
  });

  // extension.json
  var version = "1.0.9";

  // src/index.ts
  var WS_ID_PREFIX = `ai-bridge-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
  var PERMISSION_PROBE_ID = "__api_gateway_permission_probe__";
  var PORT_START = 49620;
  var PORT_END = 49629;
  var SERVICE_ID = "easyeda-bridge";
  var RETRY_DELAY_MS = 3e3;
  var RETRY_DELAY_MAX_MS = 3e4;
  var RETRY_HINT_AT = 5;
  var HEARTBEAT_INTERVAL_MS = 15e3;
  var HEARTBEAT_TICK_LATE_MS = 22500;
  var HEARTBEAT_SILENCE_LIMIT_MS = 45e3;
  var CONNECTION_TIMEOUT_MS = 2500;
  var WATCHDOG_INTERVAL_MS = 3e4;
  var OUTBOX_MAX = 16;
  var OUTBOX_TTL_MS = 6e4;
  var STORAGE_KEY_AUTO_CONNECT = "autoConnectEnabled";
  var STORAGE_KEY_LAST_PORT = "lastBridgePort";
  var SESSION_KEY_WINDOW_ID = "runApiGateway.windowId";
  var MBUS_TOPIC_STATUS = "api-gateway-status";
  var MBUS_TOPIC_CONTROL = "api-gateway-control";
  var currentPort = null;
  var handshakeVerified = false;
  var retryTimer = null;
  var heartbeatTimer = null;
  var watchdogTimer = null;
  var autoConnectEnabled = true;
  var retryCount = 0;
  var windowId = null;
  var isConnecting = false;
  var connectionSessionId = 0;
  var messageBusRegistered = false;
  var visibilityBound = false;
  var manuallyStopped = false;
  var wsIdSeq = 0;
  var activeWsId = null;
  var pendingWsIds = /* @__PURE__ */ new Set();
  var permissionBlocked = false;
  var permissionToastShown = false;
  var rememberedPort = null;
  var outbox = [];
  var lastInboundAt = 0;
  var lastHeartbeatTickAt = 0;
  var lastGraceTickAt = 0;
  function getConnectionStatus() {
    return {
      connected: handshakeVerified,
      connecting: isConnecting,
      port: currentPort,
      windowId,
      retryCount,
      stopped: manuallyStopped,
      permissionBlocked
    };
  }
  function ensureMessageBusServices() {
    if (messageBusRegistered)
      return;
    eda.sys_MessageBus.rpcService(MBUS_TOPIC_STATUS, () => getConnectionStatus());
    eda.sys_MessageBus.rpcService(MBUS_TOPIC_CONTROL, (request) => {
      if (request?.command === "reconnect") {
        performReconnect();
      } else if (request?.command === "stop") {
        performStopConnection(false);
      }
      return {
        handled: true,
        connected: handshakeVerified,
        windowId
      };
    });
    messageBusRegistered = true;
  }
  function nextConnectionSessionId() {
    connectionSessionId += 1;
    return connectionSessionId;
  }
  function isConnectionSessionActive(sessionId) {
    return sessionId === connectionSessionId;
  }
  function nextWsId() {
    wsIdSeq += 1;
    return `${WS_ID_PREFIX}-${wsIdSeq}`;
  }
  function closeWebSocketById(id) {
    if (!id)
      return;
    try {
      eda.sys_WebSocket.close(id);
    } catch {
    }
  }
  function closeActiveWebSocket() {
    closeWebSocketById(activeWsId);
    activeWsId = null;
  }
  function isExternalPermissionError(err) {
    const message = err instanceof Error ? err.message : String(err);
    return /外部交互|external interaction|permission|权限/i.test(message);
  }
  function showExternalPermissionToast() {
    if (permissionToastShown) {
      return;
    }
    permissionToastShown = true;
    eda.sys_Message.showToastMessage(
      eda.sys_I18n.text("External interaction required"),
      ESYS_ToastMessageType.ERROR
    );
  }
  function checkExternalInteractionPermission() {
    try {
      eda.sys_WebSocket.close(PERMISSION_PROBE_ID);
      return true;
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      if (/不存在已注册|not registered/i.test(message)) {
        return true;
      }
      if (!permissionBlocked) {
        console.error("[API-Gateway] External interaction probe failed:", message);
      }
      permissionBlocked = true;
      showExternalPermissionToast();
      return false;
    }
  }
  function closePendingWebSockets() {
    for (const id of pendingWsIds) {
      closeWebSocketById(id);
    }
    pendingWsIds.clear();
  }
  function sendToBridge(payload, queueOnFailure = false) {
    let text;
    try {
      text = JSON.stringify(payload);
    } catch (err) {
      console.warn("[API-Gateway] Failed to serialize message:", err instanceof Error ? err.message : String(err));
      return "failed";
    }
    if (activeWsId) {
      try {
        eda.sys_WebSocket.send(activeWsId, text);
        return "sent";
      } catch (err) {
        if (isExternalPermissionError(err)) {
          permissionBlocked = true;
          showExternalPermissionToast();
        }
        console.warn("[API-Gateway] Failed to send:", err instanceof Error ? err.message : String(err));
      }
    }
    if (queueOnFailure) {
      enqueueOutbox(payload);
      return "queued";
    }
    return "failed";
  }
  function enqueueOutbox(payload) {
    outbox.push({ payload, at: Date.now() });
    if (outbox.length > OUTBOX_MAX) {
      outbox.splice(0, outbox.length - OUTBOX_MAX);
    }
  }
  function flushOutbox() {
    if (outbox.length === 0)
      return;
    const now = Date.now();
    const queued = outbox.filter((entry) => now - entry.at <= OUTBOX_TTL_MS);
    outbox = [];
    for (let i = 0; i < queued.length; i++) {
      if (sendToBridge(queued[i].payload) !== "sent") {
        outbox = queued.slice(i);
        return;
      }
    }
  }
  function cancelConnectionFlow(resetRetryCount = true) {
    nextConnectionSessionId();
    isConnecting = false;
    clearRetryTimer();
    stopHeartbeat();
    handshakeVerified = false;
    currentPort = null;
    windowId = null;
    if (resetRetryCount) {
      retryCount = 0;
    }
    closePendingWebSockets();
    closeActiveWebSocket();
  }
  function performReconnect() {
    eda.sys_Message.showToastMessage(eda.sys_I18n.text("Reconnecting..."));
    manuallyStopped = false;
    permissionToastShown = false;
    cancelConnectionFlow();
    if (!checkExternalInteractionPermission()) {
      return;
    }
    permissionBlocked = false;
    void scanAndConnect();
  }
  function performStopConnection(showToast = true) {
    manuallyStopped = true;
    cancelConnectionFlow();
    if (showToast) {
      eda.sys_Message.showToastMessage(eda.sys_I18n.text("Connection stopped"));
    }
  }
  function reconnectAfterDrop() {
    cancelConnectionFlow();
    if (!autoConnectEnabled || manuallyStopped || permissionBlocked)
      return;
    void scanAndConnect();
  }
  async function dispatchControlCommand(command) {
    try {
      const response = await eda.sys_MessageBus.rpcCall(MBUS_TOPIC_CONTROL, { command }, 500);
      if (response?.handled) {
        if (command === "stop") {
          eda.sys_Message.showToastMessage(eda.sys_I18n.text("Connection stopped"));
        }
        return;
      }
    } catch {
    }
    ensureMessageBusServices();
    if (command === "reconnect") {
      performReconnect();
    } else {
      performStopConnection();
    }
  }
  function activate(status, arg) {
    ensureMessageBusServices();
    bindVisibilityRecovery();
    const storedValue = eda.sys_Storage.getExtensionUserConfig(STORAGE_KEY_AUTO_CONNECT);
    autoConnectEnabled = storedValue !== false;
    rememberedPort = readRememberedPort();
    startWatchdog();
    if (autoConnectEnabled) {
      if (checkExternalInteractionPermission()) {
        permissionBlocked = false;
        void scanAndConnect();
      }
    }
  }
  function deactivate() {
    stopWatchdog();
    cancelConnectionFlow(false);
  }
  function reconnect() {
    void dispatchControlCommand("reconnect");
  }
  async function about() {
    let status;
    let statusInfo = { connected: false, connecting: false, port: 0, windowId: null, retryCount: 0, stopped: false, permissionBlocked: false };
    try {
      statusInfo = await eda.sys_MessageBus.rpcCall(MBUS_TOPIC_STATUS, void 0, 300);
    } catch (e) {
    }
    if (statusInfo?.connected) {
      const portInfo = `Connected (port ${statusInfo.port})`;
      const windowInfo = statusInfo.windowId ? `
Window ID: ${statusInfo.windowId}` : "\nWindow ID: (not registered)";
      status = `${portInfo}${windowInfo}`;
    } else if (statusInfo?.connecting) {
      status = "Connecting...";
    } else if (statusInfo?.stopped) {
      status = "Disconnected (stopped manually)";
    } else if (statusInfo?.permissionBlocked) {
      status = "Disconnected (external interaction disabled)";
    } else if (statusInfo?.retryCount) {
      status = `Disconnected (retry #${statusInfo.retryCount})`;
    } else {
      status = "Disconnected";
    }
    eda.sys_Dialog.showInformationMessage(
      `API Gateway v${version}
${status}`,
      "About"
    );
  }
  async function toggleAutoConnect() {
    const enabled = eda.sys_Storage.getExtensionUserConfig(STORAGE_KEY_AUTO_CONNECT) !== false;
    const nextEnabled = !enabled;
    await eda.sys_Storage.setExtensionUserConfig(STORAGE_KEY_AUTO_CONNECT, nextEnabled);
    autoConnectEnabled = nextEnabled;
    eda.sys_Message.showToastMessage(
      eda.sys_I18n.text(nextEnabled ? "Auto-Connect enabled" : "Auto-Connect disabled")
    );
    if (nextEnabled) {
      manuallyStopped = false;
      permissionToastShown = false;
      if (!handshakeVerified && !isConnecting) {
        if (!checkExternalInteractionPermission()) {
          return;
        }
        permissionBlocked = false;
        retryCount = 0;
        void scanAndConnect();
      }
    } else {
      performStopConnection(false);
    }
  }
  function stopConnection() {
    void dispatchControlCommand("stop");
  }
  function readRememberedPort() {
    const stored = Number(eda.sys_Storage.getExtensionUserConfig(STORAGE_KEY_LAST_PORT));
    if (Number.isInteger(stored) && stored >= PORT_START && stored <= PORT_END) {
      return stored;
    }
    return null;
  }
  function resolveWindowId() {
    try {
      const cached = sessionStorage.getItem(SESSION_KEY_WINDOW_ID);
      if (cached) {
        return cached;
      }
      const created = crypto.randomUUID();
      sessionStorage.setItem(SESSION_KEY_WINDOW_ID, created);
      return created;
    } catch {
    }
    return crypto.randomUUID();
  }
  function rememberPort(port) {
    if (rememberedPort === port)
      return;
    rememberedPort = port;
    void eda.sys_Storage.setExtensionUserConfig(STORAGE_KEY_LAST_PORT, port);
  }
  function portCandidates() {
    const ports = [];
    for (let port = PORT_START; port <= PORT_END; port++) {
      ports.push(port);
    }
    if (rememberedPort === null) {
      return ports;
    }
    return [rememberedPort, ...ports.filter((port) => port !== rememberedPort)];
  }
  function nextRetryDelayMs() {
    const exponent = Math.min(Math.max(retryCount - 1, 0), 10);
    return Math.min(RETRY_DELAY_MS * 2 ** exponent, RETRY_DELAY_MAX_MS);
  }
  async function scanAndConnect() {
    if (isConnecting) {
      return;
    }
    const sessionId = nextConnectionSessionId();
    isConnecting = true;
    clearRetryTimer();
    try {
      for (const port of portCandidates()) {
        if (!isConnectionSessionActive(sessionId) || permissionBlocked) {
          return;
        }
        const found = await tryConnectToPort(port, sessionId);
        if (!isConnectionSessionActive(sessionId) || permissionBlocked) {
          return;
        }
        if (found) {
          currentPort = port;
          retryCount = 0;
          rememberPort(port);
          startHeartbeat(sessionId);
          return;
        }
      }
      if (permissionBlocked) {
        return;
      }
      retryCount++;
      const delayMs = nextRetryDelayMs();
      console.warn(`[API-Gateway] No bridge server found on ports ${PORT_START}-${PORT_END}, retrying in ${delayMs}ms...`);
      if (retryCount === RETRY_HINT_AT) {
        eda.sys_Message.showToastMessage(
          eda.sys_I18n.text("Bridge still not found"),
          ESYS_ToastMessageType.WARNING
        );
      } else {
        eda.sys_Message.showToastMessage(
          `${eda.sys_I18n.text("Bridge not found, retrying in ", void 0, void 0, String(Math.round(delayMs / 1e3)))} (${retryCount})`
        );
      }
      scheduleRetry(sessionId, delayMs);
    } finally {
      if (isConnectionSessionActive(sessionId)) {
        isConnecting = false;
      }
    }
  }
  function tryConnectToPort(port, sessionId) {
    return new Promise((resolve) => {
      let settled = false;
      let attemptFailed = false;
      let timer;
      const wsId = nextWsId();
      const settle = (success) => {
        if (settled)
          return;
        settled = true;
        pendingWsIds.delete(wsId);
        clearTimeout(timer);
        if (success) {
          activeWsId = wsId;
        } else {
          attemptFailed = true;
          if (activeWsId === wsId) {
            activeWsId = null;
          }
          closeWebSocketById(wsId);
        }
        resolve(success);
      };
      if (!isConnectionSessionActive(sessionId)) {
        resolve(false);
        return;
      }
      pendingWsIds.add(wsId);
      timer = setTimeout(() => settle(false), CONNECTION_TIMEOUT_MS);
      handshakeVerified = false;
      try {
        eda.sys_WebSocket.register(
          wsId,
          `ws://127.0.0.1:${port}/eda`,
          // 收到消息的回调（在扫描阶段处理握手，后续处理业务消息）
          async (event) => {
            if (attemptFailed) {
              closeWebSocketById(wsId);
              return;
            }
            if (!isConnectionSessionActive(sessionId)) {
              closeWebSocketById(wsId);
              return;
            }
            lastInboundAt = Date.now();
            try {
              const msg = JSON.parse(event.data);
              if (msg.type === "handshake") {
                if (msg.service !== SERVICE_ID) {
                  console.warn(`[API-Gateway] Handshake failed: unexpected service "${msg.service}"`);
                  settle(false);
                  return;
                }
                activeWsId = wsId;
                const id = resolveWindowId();
                if (sendToBridge({
                  type: "register",
                  windowId: id,
                  timestamp: Date.now()
                }) !== "sent") {
                  settle(false);
                  return;
                }
                windowId = id;
                handshakeVerified = true;
                permissionBlocked = false;
                permissionToastShown = false;
                eda.sys_Message.showToastMessage(
                  `${eda.sys_I18n.text("Bridge connected (port ", void 0, void 0, String(port))})`
                );
                settle(true);
                flushOutbox();
                return;
              }
              if (!handshakeVerified)
                return;
              await handleMessage(msg);
            } catch (err) {
              console.error("[API-Gateway] Failed to handle message:", err);
            }
          },
          // 连接建立回调（此时等待服务端主动发送 handshake）
          () => {
          }
        );
      } catch (e) {
        console.error("[API-Gateway] Failed to register WebSocket:", e);
        if (isExternalPermissionError(e)) {
          permissionBlocked = true;
          showExternalPermissionToast();
        }
        settle(false);
      }
    });
  }
  function startHeartbeat(sessionId) {
    stopHeartbeat();
    const now = Date.now();
    lastInboundAt = now;
    lastHeartbeatTickAt = now;
    lastGraceTickAt = now;
    heartbeatTimer = setInterval(() => {
      if (!isConnectionSessionActive(sessionId)) {
        stopHeartbeat();
        return;
      }
      if (!handshakeVerified)
        return;
      const tickAt = Date.now();
      const sinceLastTick = tickAt - lastHeartbeatTickAt;
      lastHeartbeatTickAt = tickAt;
      if (sinceLastTick > HEARTBEAT_TICK_LATE_MS) {
        lastGraceTickAt = tickAt;
        sendHeartbeat();
        return;
      }
      if (tickAt - Math.max(lastInboundAt, lastGraceTickAt) > HEARTBEAT_SILENCE_LIMIT_MS) {
        console.warn("[API-Gateway] Heartbeat timeout, reconnecting...");
        reconnectAfterDrop();
        return;
      }
      sendHeartbeat();
    }, HEARTBEAT_INTERVAL_MS);
  }
  function sendHeartbeat() {
    if (sendToBridge({
      type: "ping",
      id: `hb-${Date.now()}`,
      timestamp: Date.now()
    }) !== "sent") {
      reconnectAfterDrop();
      return;
    }
    flushOutbox();
  }
  function stopHeartbeat() {
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer);
      heartbeatTimer = null;
    }
  }
  function scheduleRetry(sessionId, delayMs) {
    clearRetryTimer();
    retryTimer = setTimeout(() => {
      retryTimer = null;
      if (!isConnectionSessionActive(sessionId)) {
        return;
      }
      void scanAndConnect();
    }, delayMs);
  }
  function clearRetryTimer() {
    if (retryTimer) {
      clearTimeout(retryTimer);
      retryTimer = null;
    }
  }
  function bindVisibilityRecovery() {
    if (visibilityBound)
      return;
    if (typeof document === "undefined" || typeof document.addEventListener !== "function")
      return;
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState !== "visible")
        return;
      if (!autoConnectEnabled || manuallyStopped || isConnecting)
        return;
      if (permissionBlocked) {
        if (checkExternalInteractionPermission()) {
          permissionBlocked = false;
          retryCount = 0;
          clearRetryTimer();
          void scanAndConnect();
        }
        return;
      }
      if (handshakeVerified) {
        if (Date.now() - lastInboundAt > HEARTBEAT_SILENCE_LIMIT_MS) {
          console.warn("[API-Gateway] Connection stale after tab became visible, reconnecting...");
          reconnectAfterDrop();
        } else {
          sendHeartbeat();
        }
        return;
      }
      retryCount = 0;
      clearRetryTimer();
      void scanAndConnect();
    });
    visibilityBound = true;
  }
  function startWatchdog() {
    if (watchdogTimer)
      return;
    watchdogTimer = setInterval(() => {
      if (!autoConnectEnabled || manuallyStopped)
        return;
      if (permissionBlocked) {
        if (checkExternalInteractionPermission()) {
          permissionBlocked = false;
          retryCount = 0;
          void scanAndConnect();
        }
        return;
      }
      if (handshakeVerified || isConnecting || retryTimer)
        return;
      void scanAndConnect();
    }, WATCHDOG_INTERVAL_MS);
  }
  function stopWatchdog() {
    if (watchdogTimer) {
      clearInterval(watchdogTimer);
      watchdogTimer = null;
    }
  }
  async function handleMessage(msg) {
    if (msg.type === "ping") {
      sendToBridge({
        type: "pong",
        id: msg.id,
        timestamp: Date.now()
      });
      return;
    }
    if (msg.type === "pong") {
      return;
    }
    if (msg.type === "execute" && msg.code) {
      try {
        const AsyncFunction = Object.getPrototypeOf(async () => {
        }).constructor;
        const fn = new AsyncFunction("eda", msg.code);
        const result = await fn(eda);
        const outcome = sendToBridge({
          type: "result",
          id: msg.id,
          result: result !== void 0 ? result : null,
          timestamp: Date.now()
        }, true);
        if (outcome === "failed") {
          sendToBridge({
            type: "error",
            id: msg.id,
            error: "Failed to serialize result",
            timestamp: Date.now()
          }, true);
        }
      } catch (err) {
        sendToBridge({
          type: "error",
          id: msg.id,
          error: err instanceof Error ? err.message : String(err),
          timestamp: Date.now()
        }, true);
      }
    }
  }
  return __toCommonJS(src_exports);
})();
