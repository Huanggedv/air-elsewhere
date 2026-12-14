const byId = (id) => document.getElementById(id);
const source = byId('source');
const from = byId('from');
const to = byId('to');
const speed = byId('speed');
const motion = byId('motion');
const pace = byId('pace');
const connectButton = byId('connect');
const startButton = byId('start');
const stopButton = byId('stop');
const loadButton = byId('load');
const canvas = byId('matrix');
const drawing = canvas.getContext('2d');
const hour = 3600;
const day = 24 * hour;
const localZone = 'America/Los_Angeles';
const localDate = new Intl.DateTimeFormat('sv-SE', {timeZone: localZone, year: 'numeric', month: '2-digit', day: '2-digit'});
const localClock = new Intl.DateTimeFormat('en-US', {timeZone: localZone, month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'});
const dateRange = new Intl.DateTimeFormat('en-US', {timeZone: 'UTC', month: 'short', day: 'numeric', year: 'numeric'});
const clamp = (value, limit = 1) => Math.max(0, Math.min(limit, value));
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const localFile = location.protocol === 'file:';
const previewOnly = localFile || !navigator.serial;

let builtIn;
let selection;
let display;
let link;
let busy = false;
let running = false;
let stopRequested = false;
let timeline = [];
let elapsedAtUpdate = 0;
let updatedAt = 0;
let currentRound = 1;
let appliedDuration = 240;
let painted = 0;
let previewBlack = false;
let previewStarted = !previewOnly;
let stoppedElapsed = 0;
const readyMessage = localFile
  ? 'This file is a preview. Launch Open Exhibit.command for USB control.'
  : previewOnly
    ? 'USB control is available in Google Chrome on Mac.'
    : 'Plug Feather into the Mac by USB.';

function message(text, error = false) {
  const label = byId('message');
  label.textContent = text;
  label.dataset.error = error;
}

function connection(text, online) {
  const label = byId('connection');
  label.textContent = text;
  label.dataset.state = online ? 'online' : 'offline';
}

function settings(recording) {
  const seconds = Math.max(30, Math.round(recording.samples.length * Number(speed.value) / 24));
  return {seconds, arguments: [seconds, motion.checked ? 1 : 0, Number(pace.value)].join(' ')};
}

function controls() {
  const ready = source.value === 'saved' ? builtIn : selection?.startDate === from.value && selection?.endDate === to.value;
  connectButton.hidden = previewOnly || Boolean(link);
  connectButton.disabled = busy;
  startButton.disabled = !ready || busy || (!previewOnly && !link);
  startButton.textContent = previewOnly ? 'Start Preview' : running ? 'Restart Loop' : 'Start Loop';
  stopButton.disabled = previewOnly ? !previewStarted : !link;
  loadButton.disabled = busy;
  for (const input of [source, from, to, speed]) input.disabled = busy;
  motion.disabled = previewOnly || busy;
  pace.disabled = previewOnly || busy || !motion.checked;
  const chosen = source.value === 'saved' ? builtIn : (ready ? selection : undefined);
  const limit = chosen ? settings(chosen).seconds : 0;
  const mins = Math.floor(limit / 60);
  const secs = limit % 60;
  const duration = [mins ? `${mins} min` : '', secs ? `${secs} sec` : ''].filter(Boolean).join(' ');
  byId('duration').textContent = limit ? `${duration} per loop` : '';
}

class SerialLink {
  constructor(port) {
    this.port = port;
    this.decoder = new TextDecoder();
    this.encoder = new TextEncoder();
  }

  async open() {
    await this.port.open({baudRate: 115200});
    this.reader = this.port.readable.getReader();
    this.writer = this.port.writable.getWriter();
    this.reading = this.read();
  }

  async read() {
    let buffer = '';
    try {
      while (true) {
        const {value, done} = await this.reader.read();
        if (done) break;
        buffer += this.decoder.decode(value, {stream: true});
        let end = buffer.indexOf('\n');
        while (end >= 0) {
          const line = buffer.slice(0, end).trim();
          buffer = buffer.slice(end + 1);
          this.pending?.(line);
          if (link === this) receive(line);
          end = buffer.indexOf('\n');
        }
        if (buffer.length > 4096) buffer = '';
      }
    } catch {
      // A closed USB connection is reported below.
    } finally {
      this.pending?.('ERR disconnected');
      this.reader.releaseLock();
      if (link === this) {
        link = undefined;
        running = false;
        connection('USB disconnected', false);
        byId('mode').textContent = 'Light Preview';
        message('Check the USB cable, then click Connect Feather.', true);
        this.close().catch(() => {});
        controls();
      }
    }
  }

  async command(text, reply) {
    let timer;
    const acknowledged = new Promise((resolve, reject) => {
      timer = setTimeout(() => reject(new Error('Feather did not respond.')), 2800);
      this.pending = (line) => {
        if (line === reply) resolve();
        if (line.startsWith('ERR ')) reject(new Error(line));
      };
    });
    try {
      await Promise.all([this.writer.write(this.encoder.encode(text + '\n')), acknowledged]);
    } finally {
      clearTimeout(timer);
      this.pending = undefined;
    }
  }

  async close() {
    if (this.closing) return;
    this.closing = true;
    if (this.port.readable?.locked) await this.reader.cancel().catch(() => {});
    await this.reading;
    this.writer?.releaseLock();
    await this.port.close().catch(() => {});
  }
}

async function connect() {
  if (link) return;
  if (!navigator.serial) throw new Error('Open the controls in Google Chrome on the Mac.');
  const ports = await navigator.serial.getPorts();
  let port;
  try {
    if (ports.length === 1) {
      port = ports[0];
    } else {
      message('Select Feather in Chrome’s serial port picker.');
      port = await navigator.serial.requestPort();
    }
  } catch (error) {
    if (error.name === 'NotFoundError') throw new Error('Select the Feather USB serial port to continue.');
    throw error;
  }
  const candidate = new SerialLink(port);
  try {
    await candidate.open();
  } catch {
    throw new Error('Could not open the USB port. Close the Arduino Serial Monitor, check the USB cable, and try again.');
  }
  try {
    try {
      await candidate.command('show hello', 'OK show v1');
    } catch {
      await candidate.command('show hello', 'OK show v1');
    }
  } catch {
    await candidate.close();
    throw new Error('The exhibit program did not respond. Make sure Feather has the latest exhibit program.');
  }
  link = candidate;
  connection('Feather connected', true);
}

function receive(line) {
  const parts = line.split(' ');
  if (parts[0] === 'SHOW' && parts[1] === 'STATE' && parts[2] === 'RUN') {
    [, , , appliedDuration, , , , elapsedAtUpdate, currentRound] = parts.map(Number);
    updatedAt = performance.now();
  } else if (parts[0] === 'SHOW' && parts[1] === 'STEP' && running) {
    currentRound = Number(parts[2]);
    elapsedAtUpdate = appliedDuration * 1000 * (Number(parts[3]) - 1) / Number(parts[4]);
    updatedAt = performance.now();
  } else if (line === 'ERR Berkeley servo output') {
    motion.checked = false;
    message('The mirror column stopped. Check the servo wiring and make sure the column can swing freely.', true);
    controls();
  } else if (line.startsWith('ERR LED') && running) {
    message('The LED matrix reported an error. Check the external 5 V supply or click Stop.', true);
  }
}

function showRecording(recording) {
  const dates = new Map();
  recording.samples.forEach((_, index) => {
    const date = localDate.format((recording.start + index * hour) * 1000);
    dates.set(date, (dates.get(date) ?? 0) + 1);
  });
  let offset = 0;
  timeline = [...dates].map(([date, count]) => {
    const segment = document.createElement('div');
    segment.className = 'segment';
    segment.title = date;
    segment.style.flex = count;
    const bar = document.createElement('i');
    segment.append(bar);
    const entry = {segment, bar, offset, count};
    offset += count;
    return entry;
  });
  byId('segments').replaceChildren(...timeline.map(({segment}) => segment));
  const values = recording.samples.map(([pm]) => pm);
  let low = Math.min(...values);
  let high = Math.max(...values);
  if (high - low < 8) {
    low = Math.max(0, (low + high) / 2 - 4);
    high = low + 8;
  }
  display = {...recording, low, span: high - low};
  const datesLabel = dateRange.formatRange(new Date(recording.startDate), new Date(recording.endDate));
  byId('dates').textContent = datesLabel + (recording.forecast ? ' · Includes forecasts' : '');
}

function animate(now) {
  requestAnimationFrame(animate);
  if (!display || now - painted < 50) return;
  painted = now;
  const duration = (running ? appliedDuration : settings(display).seconds) * 1000;
  const elapsed = previewBlack ? stoppedElapsed
    : previewStarted ? Math.max(0, elapsedAtUpdate + now - updatedAt) : 0;
  const progress = elapsed % duration / duration * display.samples.length;
  const index = Math.floor(progress);
  const before = display.samples[index];
  const after = display.samples[(index + 1) % display.samples.length];
  const pm = before[0] + (after[0] - before[0]) * (progress - index);
  const wind = before[1] + (after[1] - before[1]) * (progress - index);
  byId('timestamp').textContent = localClock.format((display.start + index * hour) * 1000);
  byId('pm').textContent = pm.toFixed(1);
  byId('wind').textContent = wind.toFixed(1);
  const round = (running ? currentRound : 1) + Math.floor(elapsed / duration);
  byId('round').textContent = previewBlack ? 'Stopped' : `Loop ${round}`;
  for (const {bar, offset, count} of timeline) {
    bar.style.transform = `scaleX(${previewBlack ? 0 : clamp((progress - offset) / count)})`;
  }
  const level = clamp((pm - display.low) / display.span);
  draw(previewStarted ? now : 0, level * level * (3 - 2 * level));
}

function draw(now, tint) {
  const {width, height} = canvas;
  const red = Math.round(64 + 191 * tint);
  const green = Math.round(122 - 61 * tint);
  const blue = Math.round(245 - 222 * tint);
  const color = `${red}, ${green}, ${blue}`;
  drawing.fillStyle = '#111';
  drawing.fillRect(0, 0, width, height);
  const mist = drawing.createRadialGradient(width / 2, height * .52, 15, width / 2, height * .5, width * .59);
  mist.addColorStop(0, `rgba(${color}, ${previewBlack ? 0 : .22})`);
  mist.addColorStop(1, `rgba(${color}, 0)`);
  drawing.fillStyle = mist;
  drawing.fillRect(0, 0, width, height);
  for (let x = 0; x < 8; x++) {
    const brightness = .16 + .78 * (.5 + .5 * Math.cos(2 * Math.PI * (1.12 * x / 7 + now / 5000 - .06)));
    drawing.fillStyle = previewBlack ? '#242c3a' : `rgba(${color}, ${brightness})`;
    drawing.shadowBlur = previewBlack ? 0 : 22 * brightness;
    drawing.shadowColor = `rgb(${color})`;
    for (let y = 0; y < 8; y++) {
      drawing.beginPath();
      drawing.arc(width / 2 + (x - 3.5) * 36, height / 2 + (y - 3.5) * 36, 6.5, 0, 2 * Math.PI);
      drawing.fill();
    }
  }
  drawing.shadowBlur = 0;
}

async function weatherJson(host, path, params) {
  const response = await fetch(`https://${host}/v1/${path}?${params}`, {signal: AbortSignal.timeout(12000)});
  if (!response.ok) throw new Error('Open-Meteo did not return data for these dates.');
  return (await response.json()).hourly;
}

async function fetchRecording(startDate, endDate) {
  const startUtc = Date.parse(startDate + 'T00:00:00Z') / 1000;
  const endUtc = Date.parse(endDate + 'T00:00:00Z') / 1000;
  if (!Number.isFinite(endUtc - startUtc) || endUtc < startUtc || endUtc - startUtc >= 7 * day || startDate < '2024-01-01') {
    throw new Error('Choose a range of up to 7 days starting on or after January 1, 2024.');
  }
  const queryEnd = new Date((endUtc + day) * 1000).toISOString().slice(0, 10);
  const today = localDate.format(new Date());
  const forecast = endDate >= today;
  const params = new URLSearchParams({latitude: '37.8716', longitude: '-122.2727', timeformat: 'unixtime',
    start_date: startDate, end_date: queryEnd, timezone: 'GMT'});
  const airParams = new URLSearchParams(params);
  airParams.set('hourly', 'pm2_5');
  const windParams = new URLSearchParams(params);
  windParams.set('hourly', 'wind_speed_10m');
  const wind = forecast ? ['api.open-meteo.com', 'forecast'] : ['archive-api.open-meteo.com', 'archive'];
  const [airData, windData] = await Promise.all([
    weatherJson('air-quality-api.open-meteo.com', 'air-quality', airParams),
    weatherJson(...wind, windParams),
  ]);
  const byHour = new Map(windData.time.map((time, i) => [time, windData.wind_speed_10m[i]]));
  let start;
  const samples = [];
  const days = new Set();
  for (const [i, time] of airData.time.entries()) {
    const date = localDate.format(time * 1000);
    if (date < startDate || date > endDate) continue;
    start ??= time;
    const pair = [airData.pm2_5[i], byHour.get(time)];
    if (time !== start + samples.length * hour || !pair.every((value) => Number.isFinite(value) && value >= 0 && value <= 2000)) {
      throw new Error('Some hourly data is missing. Try an earlier date range.');
    }
    days.add(date);
    samples.push(pair);
  }
  const end = start + samples.length * hour;
  if (days.size !== (endUtc - startUtc) / day + 1 || samples.length > 169 ||
      localDate.format((start - hour) * 1000) >= startDate || localDate.format(end * 1000) <= endDate) {
    throw new Error('Could not load the full date range. Try different dates.');
  }
  return {start, samples, startDate, endDate, forecast};
}

function preparePreview(recording) {
  showRecording(recording);
  updatedAt = performance.now();
  elapsedAtUpdate = 0;
  previewBlack = false;
}

source.addEventListener('change', () => {
  byId('custom').hidden = source.value === 'saved';
  if (source.value === 'saved') {
    if (!running && builtIn) preparePreview(builtIn);
    message(running ? 'Click Restart Loop to switch to the built-in four days.' : readyMessage);
  }
  controls();
});
for (const input of [from, to]) input.addEventListener('change', controls);
loadButton.addEventListener('click', async () => {
  busy = true;
  stopRequested = false;
  controls();
  message('Loading Berkeley data from Open-Meteo…');
  try {
    selection = await fetchRecording(from.value, to.value);
    if (!running) preparePreview(selection);
    message(`Loaded ${selection.samples.length} hours. Click ${startButton.textContent} to play these dates.`);
  } catch (error) {
    message(`${error.name === 'TypeError' ? 'Could not reach Open-Meteo.' : error.message} The built-in four days are available offline.`, true);
  } finally {
    if (stopRequested && running) {
      try {
        await stopShow();
      } catch (error) {
        message(error.message, true);
      }
    }
    busy = false;
    controls();
  }
});

async function stopShow() {
  await link.command('stop', 'OK stop');
  stoppedElapsed = (elapsedAtUpdate + performance.now() - updatedAt) % (appliedDuration * 1000);
  running = false;
  previewBlack = true;
  byId('mode').textContent = 'Stopped';
  message('The LED matrix and mirror column have stopped.');
}

connectButton.addEventListener('click', async () => {
  busy = true;
  controls();
  message('Connecting…');
  try {
    await connect();
    message('');
  } catch (error) {
    message(error.message, true);
  } finally {
    busy = false;
    controls();
  }
});

startButton.addEventListener('click', async () => {
  const recording = source.value === 'saved' ? builtIn : selection;
  if (previewOnly) {
    previewStarted = true;
    preparePreview(recording);
    byId('mode').textContent = 'Light Preview';
    message('Preview running in this browser.');
    controls();
    return;
  }
  const target = settings(recording);
  busy = true;
  stopRequested = false;
  controls();
  try {
    message('Sending hourly data to Feather…');
    await link.command(`show begin ${recording.start} ${recording.samples.length}`, 'OK show begin');
    for (const [pm, wind] of recording.samples) {
      if (stopRequested) break;
      await link.command(`show row ${pm.toFixed(2)} ${wind.toFixed(2)}`, 'OK show row');
    }
    if (!stopRequested) {
      await link.command(`show start ${target.arguments} loaded`, 'OK show start');
      running = true;
      preparePreview(recording);
      appliedDuration = target.seconds;
      currentRound = 1;
      byId('mode').textContent = 'Exhibit Running';
      message('The exhibit is looping. Click Stop to end playback.');
    }
    if (stopRequested) await stopShow();
  } catch (error) {
    message(error.message, true);
    if (stopRequested && link) {
      try {
        await stopShow();
      } catch (stopError) {
        message(stopError.message, true);
      }
    }
  } finally {
    busy = false;
    controls();
  }
});

stopButton.addEventListener('click', async () => {
  if (previewOnly) {
    stoppedElapsed = (elapsedAtUpdate + performance.now() - updatedAt) % (settings(display).seconds * 1000);
    previewStarted = false;
    previewBlack = true;
    byId('mode').textContent = 'Stopped';
    message('Preview stopped.');
    controls();
    return;
  }
  if (busy) {
    stopRequested = true;
    return;
  }
  busy = true;
  controls();
  try {
    await stopShow();
  } catch (error) {
    message(error.message, true);
  } finally {
    busy = false;
    controls();
  }
});

for (const input of [speed, pace, motion]) {
  input.addEventListener('change', async () => {
    controls();
    if (!running || busy) {
      if (input === speed && !previewBlack) {
        updatedAt = performance.now();
        elapsedAtUpdate = 0;
      }
      return;
    }
    busy = true;
    stopRequested = false;
    controls();
    try {
      await link.command(`show tempo ${settings(display).arguments}`, 'OK show tempo');
      if (stopRequested) await stopShow();
      else message('Playback settings updated.');
    } catch (error) {
      message(error.message, true);
    } finally {
      busy = false;
      controls();
    }
  });
}

controls();
try {
  builtIn = JSON.parse(byId('built-in-data').textContent);
  from.value = builtIn.startDate;
  to.value = builtIn.endDate;
  preparePreview(builtIn);
  if (previewOnly) connection('Preview mode', false);
  message(readyMessage);
  controls();
  requestAnimationFrame(animate);
} catch {
  message('Could not open the built-in data. Reopen the controls using Open Exhibit.command.', true);
}
