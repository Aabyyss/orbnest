/*
 * Study clock — Streamlit custom component (protocol v1, no build step).
 *
 * The Python side owns the session (SQLite). This file only paints the clock
 * from the snapshot it receives and posts user intents back as component
 * values. Every value carries a unique id so the server can ignore the
 * repeated value Streamlit replays on the following reruns.
 */
(function () {
  'use strict';

  var API_VERSION = 1;
  var FRAME_HEIGHT = 520;
  var MAX_MINUTES = 240;
  var RADIUS = 105;
  var CIRCUMFERENCE = 2 * Math.PI * RADIUS;

  var PRESETS = {
    pomodoro:   { minutes: 25, label: 'FOCUS SESSION',   status: 'Ready for Deep Focus', icon: '🍅', text: 'Pomodoro 25m' },
    shortBreak: { minutes: 5,  label: 'REST & RECHARGE', status: 'Gentle Rest Period',   icon: '☕', text: 'Break 5m' },
    longBreak:  { minutes: 15, label: 'REST & RECHARGE', status: 'Gentle Rest Period',   icon: '🌿', text: 'Rest 15m' },
    deepWork:   { minutes: 50, label: 'FOCUS SESSION',   status: 'Ready for Deep Focus', icon: '⚡', text: 'Deep 50m' },
    stopwatch:  { minutes: 0,  label: 'OPEN FOCUS',      status: 'Open-ended session',   icon: '⏳', text: 'Stopwatch' },
    custom:     { minutes: 25, label: 'FOCUS SESSION',   status: 'Ready for Deep Focus', icon: '⭐', text: 'Custom' }
  };

  var els = {};
  var snapshot = null;
  var config = { initial_minutes: 25, chime: true, custom_presets: [], partner: {} };
  var selection = { mode: 'pomodoro', minutes: 25 };
  var receivedAt = 0;
  var lastStatus = 'idle';
  var chimedFor = null;
  var pending = false;
  var presetsKey = '';

  // ------------------------------------------------------------------ bridge

  function send(type, payload) {
    var message = { isStreamlitMessage: true, type: type };
    if (payload) {
      Object.keys(payload).forEach(function (key) { message[key] = payload[key]; });
    }
    window.parent.postMessage(message, '*');
  }

  function setComponentValue(value) {
    send('streamlit:setComponentValue', { value: value, dataType: 'json' });
  }

  function postAction(payload) {
    if (pending) { return; }
    pending = true;
    payload.id = String(Date.now()) + '-' + Math.random().toString(36).slice(2, 8);
    setComponentValue(payload);
  }

  // ------------------------------------------------------------------- utils

  function isBreakMode(mode) {
    return mode === 'shortBreak' || mode === 'longBreak';
  }

  function pad2(value) {
    return (value < 10 ? '0' : '') + value;
  }

  function formatTime(totalSeconds) {
    var secs = Math.max(0, Math.floor(totalSeconds));
    var hours = Math.floor(secs / 3600);
    var minutes = Math.floor((secs % 3600) / 60);
    var seconds = secs % 60;
    if (hours > 0) {
      return hours + ':' + pad2(minutes) + ':' + pad2(seconds);
    }
    return pad2(minutes) + ':' + pad2(seconds);
  }

  function pick(list) {
    if (!list || !list.length) { return ''; }
    return list[Math.floor(Math.random() * list.length)];
  }

  function setMood(text) {
    if (text) { els.mood.textContent = text; }
  }

  function quotesFor(mode, kind) {
    var partner = config.partner || {};
    if (kind === 'break' || isBreakMode(mode)) { return partner.break_quotes || []; }
    if (kind === 'done') { return partner.done_quotes || []; }
    return partner.quotes || [];
  }

  function celebrate() {
    if (!els.badge) { return; }
    els.badge.classList.add('celebrating');
    setTimeout(function () { els.badge.classList.remove('celebrating'); }, 2400);
  }

  function playChime() {
    if (!config.chime) { return; }
    try {
      var AudioCtx = window.AudioContext || window.webkitAudioContext;
      var ctx = new AudioCtx();
      [587.33, 739.99, 880].forEach(function (freq, index) {
        var osc = ctx.createOscillator();
        var gain = ctx.createGain();
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.type = 'sine';
        var start = ctx.currentTime + index * 0.16;
        osc.frequency.setValueAtTime(freq, start);
        gain.gain.setValueAtTime(0.0001, start);
        gain.gain.exponentialRampToValueAtTime(0.26, start + 0.03);
        gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.95);
        osc.start(start);
        osc.stop(start + 1);
      });
    } catch (err) {
      /* audio is best-effort */
    }
  }

  // -------------------------------------------------------------------- view

  function isRunning() {
    return !!(snapshot && snapshot.status === 'running');
  }

  function currentMode() {
    if (isRunning()) { return snapshot.mode || 'pomodoro'; }
    return selection.mode;
  }

  function paint() {
    if (!els.digits) { return; }
    var mode = currentMode();
    var preset = PRESETS[mode] || PRESETS.pomodoro;
    var running = isRunning();
    var planned = running ? (snapshot.planned_minutes || 0) : selection.minutes;
    var total = planned * 60;
    var displayed = total;
    var fraction = 0;

    if (running) {
      var elapsed = (snapshot.elapsed_seconds || 0) + (Date.now() - receivedAt) / 1000;
      if (planned > 0) {
        displayed = Math.max(0, total - elapsed);
        fraction = Math.min(1, Math.max(0, elapsed / total));
      } else {
        displayed = elapsed;
        fraction = 0;
      }
    }

    els.digits.textContent = formatTime(displayed);
    els.circle.style.strokeDashoffset = CIRCUMFERENCE * fraction;
    els.circle.style.stroke = isBreakMode(mode) ? 'url(#breakGrad)' : 'url(#ringGrad)';
    els.label.textContent = preset.label;

    els.toggle.textContent = running ? '⏹ FINISH & LOG' : '▶ START';
    els.toggle.classList.toggle('ctrl-btn-primary', !running);
    els.reset.textContent = running ? '✖ CANCEL' : '↺ RESET';
    els.add.textContent = '+5 MIN';

    if (running) {
      var subject = (snapshot.subject || 'Study').toUpperCase();
      els.status.textContent = (isBreakMode(mode) ? 'RESTING · ' : 'TRACKING · ') + subject;
    } else if (snapshot && snapshot.last_result) {
      els.status.textContent = 'Session Finished! Logged to your ledger';
    } else {
      els.status.textContent = preset.status;
    }

    var rounds = (snapshot && snapshot.rounds) || 0;
    var filled = rounds === 0 ? 0 : (rounds % 4 === 0 ? 4 : rounds % 4);
    els.dots.forEach(function (dot, index) {
      dot.classList.toggle('filled', index < filled);
    });
  }

  function highlightPreset() {
    els.presetBar.querySelectorAll('.preset-btn').forEach(function (button) {
      var mode = button.dataset.mode;
      var mins = parseInt(button.dataset.mins, 10) || 0;
      var active = !isRunning() && mode === selection.mode && mins === selection.minutes;
      button.classList.toggle('active', active);
      button.disabled = isRunning();
    });
  }

  function selectPreset(mode, minutes) {
    if (isRunning() || pending) { return; }
    selection = { mode: mode, minutes: minutes };
    setMood(pick(quotesFor(mode, isBreakMode(mode) ? 'break' : 'focus')));
    paint();
    highlightPreset();
  }

  function buildPresets() {
    var custom = config.custom_presets || [];
    var key = JSON.stringify(custom);
    if (key === presetsKey) { return; }
    presetsKey = key;

    els.presetBar.innerHTML = '';
    var order = ['pomodoro', 'shortBreak', 'longBreak', 'deepWork', 'stopwatch'];
    var items = order.map(function (mode) {
      return { mode: mode, minutes: PRESETS[mode].minutes, icon: PRESETS[mode].icon, text: PRESETS[mode].text };
    });
    custom.forEach(function (preset) {
      items.push({ mode: 'custom', minutes: preset.minutes, icon: '⭐', text: preset.label + ' ' + preset.minutes + 'm' });
    });

    items.forEach(function (item) {
      var button = document.createElement('button');
      button.className = 'preset-btn';
      button.dataset.mode = item.mode;
      button.dataset.mins = String(item.minutes);
      button.title = item.text;
      button.innerHTML = '<span class="pe">' + item.icon + '</span> ' + item.text;
      button.addEventListener('click', function () { selectPreset(item.mode, item.minutes); });
      els.presetBar.appendChild(button);
    });
    highlightPreset();
  }

  function applyConfig(newConfig) {
    if (!newConfig) { return; }
    config = newConfig;
    var partner = config.partner || {};
    if (partner.avatar_svg) { els.badge.innerHTML = partner.avatar_svg; }
    els.name.textContent = partner.name ? (partner.emoji ? partner.emoji + ' ' + partner.name : partner.name) : '';
    buildPresets();
  }

  function applySnapshot(newSnapshot, disabled) {
    var previous = snapshot;
    snapshot = newSnapshot || { status: 'idle' };
    receivedAt = Date.now();
    pending = false;

    var running = snapshot.status === 'running';

    if (running) {
      if (lastStatus !== 'running') {
        setMood(pick(quotesFor(snapshot.mode, isBreakMode(snapshot.mode) ? 'break' : 'focus')));
      }
      chimedFor = null;
    } else if (previous && previous.status === 'running') {
      setMood(pick(quotesFor(null, 'done')));
      celebrate();
      selection = { mode: 'pomodoro', minutes: config.initial_minutes || 25 };
    }

    lastStatus = snapshot.status;
    els.toggle.disabled = !!disabled;
    els.reset.disabled = !!disabled;
    els.add.disabled = !!disabled;
    paint();
    highlightPreset();
  }

  // ----------------------------------------------------------------- actions

  function onToggle() {
    if (isRunning()) {
      postAction({ action: 'finish' });
      return;
    }
    postAction({ action: 'start', mode: selection.mode, minutes: selection.minutes });
  }

  function onReset() {
    if (isRunning()) {
      postAction({ action: 'cancel' });
      return;
    }
    paint();
    highlightPreset();
  }

  function onAdd() {
    if (isRunning()) {
      postAction({ action: 'extend', minutes: 5 });
      return;
    }
    selection.minutes = Math.min(MAX_MINUTES, selection.minutes + 5);
    if (selection.minutes !== 0) { selection.mode = selection.mode === 'stopwatch' ? 'custom' : selection.mode; }
    paint();
    highlightPreset();
  }

  // -------------------------------------------------------------------- tick

  function tick() {
    if (!isRunning()) { return; }
    var planned = snapshot.planned_minutes || 0;
    paint();
    if (planned <= 0) { return; }
    var remaining = planned * 60 - ((snapshot.elapsed_seconds || 0) + (Date.now() - receivedAt) / 1000);
    if (remaining <= 0 && chimedFor !== snapshot.started_at) {
      chimedFor = snapshot.started_at;
      playChime();
      celebrate();
      setMood(pick(quotesFor(snapshot.mode, 'done')));
    }
  }

  // ---------------------------------------------------------------- bootstrap

  function buildTicks() {
    var group = document.getElementById('ticks');
    var NS = 'http://www.w3.org/2000/svg';
    for (var i = 0; i < 60; i++) {
      var angle = (i * 6) * Math.PI / 180;
      var isMajor = i % 5 === 0;
      var outer = 119;
      var inner = isMajor ? 111 : 115;
      var line = document.createElementNS(NS, 'line');
      line.setAttribute('x1', (120 + inner * Math.cos(angle)).toFixed(2));
      line.setAttribute('y1', (120 + inner * Math.sin(angle)).toFixed(2));
      line.setAttribute('x2', (120 + outer * Math.cos(angle)).toFixed(2));
      line.setAttribute('y2', (120 + outer * Math.sin(angle)).toFixed(2));
      if (isMajor) { line.setAttribute('class', 'major'); }
      group.appendChild(line);
    }
  }

  function init() {
    els = {
      digits: document.getElementById('clockDigits'),
      label: document.getElementById('clockLabel'),
      circle: document.getElementById('progressCircle'),
      toggle: document.getElementById('mainToggleBtn'),
      reset: document.getElementById('resetBtn'),
      add: document.getElementById('addBtn'),
      status: document.getElementById('sessionStatus'),
      mood: document.getElementById('companionMood'),
      badge: document.getElementById('companionBadge'),
      name: document.getElementById('companionName'),
      presetBar: document.getElementById('presetBar'),
      dots: Array.prototype.slice.call(document.querySelectorAll('.cycle-dot'))
    };

    els.circle.style.strokeDasharray = CIRCUMFERENCE;
    els.circle.style.strokeDashoffset = 0;

    buildTicks();

    els.toggle.addEventListener('click', onToggle);
    els.reset.addEventListener('click', onReset);
    els.add.addEventListener('click', onAdd);

    window.addEventListener('message', function (event) {
      var data = event.data;
      if (!data || data.type !== 'streamlit:render') { return; }
      var args = data.args || {};
      applyConfig(args.config);
      applySnapshot(args.snapshot, data.disabled);
    });

    send('streamlit:componentReady', { apiVersion: API_VERSION });
    send('streamlit:setFrameHeight', { height: FRAME_HEIGHT });

    paint();
    setInterval(tick, 250);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
