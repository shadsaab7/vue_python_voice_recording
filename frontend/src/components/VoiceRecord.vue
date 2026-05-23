<template>
  <div class="recorder-card">
    <!-- Header -->
    <div class="top">
      <div class="label">Voice recorder</div>
      <canvas ref="canvasRef" class="waveform" />
      <div class="divider" />
    </div>

    <!-- Permission error -->
    <p v-if="permError" class="perm-error">
      Microphone access denied. Please allow permissions and reload.
    </p>

    <!-- Timer + controls -->
    <div class="controls">
      <div class="timer" v-html="formattedTime" />
      <div class="btns">
        <button
          v-if="isRecording"
          class="btn-pause"
          :aria-label="isPaused ? 'Resume' : 'Pause'"
          @click="togglePause"
        >
          <svg v-if="!isPaused" width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
            <rect x="5" y="4" width="4" height="16" rx="1"/>
            <rect x="15" y="4" width="4" height="16" rx="1"/>
          </svg>
          <svg v-else width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
            <polygon points="5,3 19,12 5,21"/>
          </svg>
        </button>

        <button
          class="btn-rec"
          :class="isRecording ? 'recording' : 'idle'"
          :aria-label="isRecording ? 'Stop' : 'Record'"
          @click="isRecording ? stopRecording() : startRecording()"
        >
          <!-- Stop square -->
          <svg v-if="isRecording" width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
            <rect x="4" y="4" width="16" height="16" rx="2"/>
          </svg>
          <!-- Record circle -->
          <svg v-else width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
            <circle cx="12" cy="12" r="6"/>
          </svg>
        </button>
      </div>
    </div>

    <!-- Recording status -->
    <div v-if="isRecording" class="status-row">
      <span class="status-dot" :class="{ paused: isPaused }" />
      <span class="status-text">{{ isPaused ? 'Paused' : 'Recording…' }}</span>
    </div>

    <!-- Upload status (hook your fetch here) -->
    <transition name="slide">
      <div v-if="uploadState" class="upload-banner" :class="uploadState.type">
        <svg v-if="uploadState.type === 'uploading'" class="spin" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M21 12a9 9 0 1 1-6.219-8.56"/>
        </svg>
        <svg v-else-if="uploadState.type === 'success'" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
          <polyline points="20 6 9 17 4 12"/>
        </svg>
        <svg v-else width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/>
        </svg>
        {{ uploadState.message }}
      </div>
    </transition>

    <!-- Recordings list -->
    <div class="recordings">
      <div class="rec-header">Recordings</div>
      <div class="rec-list">
        <p v-if="recordings.length === 0" class="empty-recs">No recordings yet</p>

        <div v-for="(rec, i) in recordings" :key="rec.id" class="rec-item">
          <span class="rec-num">{{ String(rec.id).padStart(2, '0') }}</span>

          <div class="rec-bar">
            <div class="rec-bar-fill" :style="{ width: rec.progress + '%' }" />
          </div>

          <span class="rec-dur">{{ rec.duration ? fmtDuration(rec.duration) : '—' }}</span>

          <!-- Upload to backend button -->
          <button
            class="rec-upload"
            :class="{ uploading: rec.uploading, done: rec.uploaded }"
            :disabled="rec.uploading || rec.uploaded"
            :aria-label="rec.uploaded ? 'Uploaded' : 'Upload'"
            @click="uploadRecording(rec)"
          >
            <svg v-if="rec.uploaded" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
              <polyline points="20 6 9 17 4 12"/>
            </svg>
            <svg v-else-if="rec.uploading" class="spin" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M21 12a9 9 0 1 1-6.219-8.56"/>
            </svg>
            <svg v-else width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="16 16 12 12 8 16"/><line x1="12" y1="12" x2="12" y2="21"/>
              <path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3"/>
            </svg>
          </button>

          <!-- Play/stop -->
          <button
            class="rec-play"
            :class="{ playing: playingId === rec.id }"
            :aria-label="playingId === rec.id ? 'Stop' : 'Play'"
            @click="togglePlay(rec, i)"
          >
            <svg v-if="playingId === rec.id" width="10" height="10" viewBox="0 0 24 24" fill="currentColor">
              <rect x="4" y="4" width="16" height="16" rx="1"/>
            </svg>
            <svg v-else width="10" height="10" viewBox="0 0 24 24" fill="currentColor">
              <polygon points="5,3 19,12 5,21"/>
            </svg>
          </button>

          <!-- Delete -->
          <button class="rec-del" aria-label="Delete" @click="deleteRec(i, rec)">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="3 6 5 6 21 6"/>
              <path d="M19 6l-1 14H6L5 6"/>
              <path d="M10 11v6M14 11v6"/>
              <path d="M9 6V4h6v2"/>
            </svg>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'

// ─── Props / emits ────────────────────────────────────────────────────────
// emit('upload', { blob, filename, durationMs }) — parent handles the actual fetch
const emit = defineEmits(['upload'])

// ─── State ────────────────────────────────────────────────────────────────
const canvasRef   = ref(null)
const isRecording = ref(false)
const isPaused    = ref(false)
const permError   = ref(false)
const recordings  = ref([])
const playingId   = ref(null)
const uploadState = ref(null) // { type: 'uploading'|'success'|'error', message }

let mediaRecorder  = null
let audioCtx       = null
let analyser       = null
let source         = null
let stream         = null
let chunks         = []
let rafId          = null
let timerInterval  = null
let startTime      = 0
let elapsed        = ref(0)
let recCounter     = 0
let currentAudio   = null
let uploadBannerTimer = null

// ─── Timer ────────────────────────────────────────────────────────────────
const formattedTime = computed(() => {
  const s   = Math.floor(elapsed.value / 1000)
  const m   = Math.floor(s / 60)
  const sec = s % 60
  return `${String(m).padStart(2, '0')}<span>:${String(sec).padStart(2, '0')}</span>`
})

function startTimer() {
  startTime = Date.now() - elapsed.value
  timerInterval = setInterval(() => { elapsed.value = Date.now() - startTime }, 250)
}
function stopTimer() { clearInterval(timerInterval) }

// ─── Waveform ─────────────────────────────────────────────────────────────
function initCanvas() {
  const canvas = canvasRef.value
  if (!canvas) return
  const dpr = window.devicePixelRatio || 1
  canvas.width  = canvas.offsetWidth * dpr
  canvas.height = 80 * dpr
  canvas.getContext('2d').scale(dpr, dpr)
}

function drawIdle() {
  const canvas = canvasRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  const w = canvas.offsetWidth, h = 80
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  const barCount = 48, gap = 3
  const barW = (w - gap * (barCount - 1)) / barCount
  ctx.fillStyle = 'rgba(128,128,128,0.15)'
  for (let i = 0; i < barCount; i++) {
    const bh = 4 + Math.sin(i * 0.4) * 2
    ctx.beginPath()
    ctx.roundRect(i * (barW + gap), (h - bh) / 2, barW, bh, 2)
    ctx.fill()
  }
}

function drawWave(dataArray) {
  const canvas = canvasRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  const dpr = window.devicePixelRatio || 1
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  const w = canvas.offsetWidth, h = 80
  const barCount = 48, gap = 3
  const barW = (w - gap * (barCount - 1)) / barCount
  const slice = Math.floor(dataArray.length / barCount)
  for (let i = 0; i < barCount; i++) {
    let sum = 0
    for (let j = 0; j < slice; j++) sum += dataArray[i * slice + j]
    const norm = (sum / slice) / 255
    const bh   = Math.max(4, norm * 60)
    ctx.fillStyle = `rgba(239,68,68,${(0.4 + norm * 0.6).toFixed(2)})`
    ctx.beginPath()
    ctx.roundRect(i * (barW + gap), (h - bh) / 2, barW, bh, 2)
    ctx.fill()
  }
}

function animate() {
  if (!analyser) return
  const buf = new Uint8Array(analyser.frequencyBinCount)
  analyser.getByteFrequencyData(buf)
  drawWave(buf)
  rafId = requestAnimationFrame(animate)
}

// ─── Fetch recordings on mount ────────────────────────────────────────────
async function fetchRecordings() {
  try {
    const response = await fetch('http://localhost:8000/recordings')
    if (!response.ok) throw new Error(`HTTP ${response.status}`)

    const data = await response.json()  // [{ name, url }, ...]

    // map server shape → component shape
    recordings.value = data.map((file, i) => ({
      id:             i + 1,
      url:            file.url,           // http://localhost:8000/recordings/<filename>
      blob:           null,               // already on server, no local blob
      mimeType:       null,
      duration:       0,                  // API doesn't return duration
      progress:       0,
      uploading:      false,
      uploaded:       true,               // already on server
      serverFilename: file.name,
      error:          null,
    }))

    // keep recCounter in sync so new recordings don't get duplicate IDs
    recCounter = recordings.value.length

  } catch (err) {
    console.error('Failed to load recordings:', err.message)
  }
}

onMounted(() => {
  fetchRecordings()
  drawIdle()
})

// ─── Recording ────────────────────────────────────────────────────────────
async function startRecording() {
   
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true })
  } catch {
    permError.value = true
    return
  }

  initCanvas()

  audioCtx = new AudioContext()
  analyser = audioCtx.createAnalyser()
  analyser.fftSize = 256
  source = audioCtx.createMediaStreamSource(stream)
  source.connect(analyser)

  chunks = []
  const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
    ? 'audio/webm;codecs=opus'
    : 'audio/mp4'

  mediaRecorder = new MediaRecorder(stream, { mimeType })
  mediaRecorder.ondataavailable = e => { if (e.data.size > 0) chunks.push(e.data) }
  mediaRecorder.onstop = saveRecording   // saveRecording now auto-uploads
  mediaRecorder.start(100)

  isRecording.value = true
  isPaused.value    = false
  elapsed.value     = 0
  startTimer()
  animate()
}

function stopRecording() {
  mediaRecorder?.stop()                  // triggers onstop → saveRecording
  stream?.getTracks().forEach(t => t.stop())
  stopTimer()
  cancelAnimationFrame(rafId)
  audioCtx?.close()
  audioCtx  = null
  analyser  = null
  isRecording.value = false
  isPaused.value    = false
  elapsed.value     = 0
  drawIdle()
}

async function saveRecording() {

  const mimeType = mediaRecorder?.mimeType || 'audio/webm'
  const ext      = mimeType.includes('mp4') ? 'm4a' : 'webm'
  const filename = `recording_${Date.now()}.${ext}`
  const blob     = new Blob(chunks, { type: mimeType })

  recCounter++
  const rec = {
    id:             recCounter,
    url:            null,          // will be set to server URL after upload
    blob:           null,          // cleared after upload to free memory
    mimeType,
    filename,
    duration:       elapsed.value,
    progress:       0,
    uploading:      true,          // show spinner immediately
    uploaded:       false,
    serverFilename: null,
    error:          null,
  }
  recordings.value.push(rec)
  setUploadBanner('uploading', 'Saving recording…')

  try {
  
    const formData = new FormData()
    formData.append('file', blob, filename)

    const response = await fetch('http://localhost:8000/upload-audio', {
      method: 'POST',
      body:   formData,
    })
  
    if (!response.ok) {
      const err = await response.json().catch(() => ({}))
      throw new Error(err.detail || `HTTP ${response.status}`)
    }

    const data = await response.json()  // { message, filename }

    // point playback at the server — no local blob needed anymore
    rec.serverFilename = data.filename
    rec.url            = `http://localhost:8000/recordings/${data.filename}`
    rec.uploaded       = true
    rec.error          = null

    console.log(rec)
    setUploadBanner('success', 'Recording saved')
  } catch (err) {
    // keep a local fallback URL so playback still works offline
    rec.url   = URL.createObjectURL(blob)
    rec.error = err.message
    setUploadBanner('error', `Save failed: ${err.message} — playing locally`)
  } finally {
    rec.uploading = false
    rec.blob      = null   // free memory regardless
  }
}

function togglePause() {
  if (!mediaRecorder) return
  if (!isPaused.value) {
    mediaRecorder.pause()
    stopTimer()
    isPaused.value = true
    cancelAnimationFrame(rafId)
    drawIdle()
  } else {
    mediaRecorder.resume()
    startTimer()
    isPaused.value = false
    animate()
  }
}



// ─── Upload ───────────────────────────────────────────────────────────────
// ⚠️  Replace this function body with your actual fetch to the Python backend.
// The component emits('upload', payload) for parent-driven uploads,
// OR you can call your API directly here.
async function uploadRecording(rec) {
  rec.uploading = true
  setUploadBanner('uploading', 'Uploading…')

  try {
    const ext = rec.mimeType.includes('mp4') ? 'm4a' : 'webm'
    const filename = `recording_${rec.id}_${Date.now()}.${ext}`

    const formData = new FormData()
    formData.append('file', rec.blob, filename)  // your API expects `file`

    const response = await fetch('http://localhost:8000/upload-audio', {
      method: 'POST',
      body: formData,
      // no Content-Type header — let the browser set multipart boundary
    })

    if (!response.ok) {
      const err = await response.json().catch(() => ({}))
      throw new Error(err.detail || `HTTP ${response.status}`)
    }

    const data = await response.json()  // { message, filename }
    rec.uploaded = true
    rec.serverFilename = data.filename  // store for delete later
    setUploadBanner('success', 'Uploaded successfully')
  } catch (err) {
    setUploadBanner('error', `Upload failed: ${err.message}`)
  } finally {
    rec.uploading = false
  }
}

function setUploadBanner(type, message) {
  clearTimeout(uploadBannerTimer)
  uploadState.value = { type, message }
  if (type !== 'uploading') {
    uploadBannerTimer = setTimeout(() => { uploadState.value = null }, 3500)
  }
}

// ─── Playback ─────────────────────────────────────────────────────────────
function togglePlay(rec, i) {
  if (currentAudio) { currentAudio.pause(); currentAudio = null }
  if (playingId.value === rec.id) { playingId.value = null; return }

  playingId.value = rec.id
  const audio = new Audio(rec.url)
  currentAudio = audio

  audio.ontimeupdate = () => {
    recordings.value[i].progress = audio.duration
      ? (audio.currentTime / audio.duration) * 100
      : 0
  }
  audio.onended = () => {
    recordings.value[i].progress = 0
    playingId.value  = null
    currentAudio     = null
  }
  audio.play()
}

async function deleteRec(i, rec) {
  if (playingId.value === rec.id) {
    currentAudio?.pause()
    currentAudio = null
    playingId.value = null
  }

  // if already uploaded to server, delete there too
  if (rec.serverFilename) {
    await fetch(`http://localhost:8000/recordings/${rec.serverFilename}`, {
      method: 'DELETE',
    }).catch(() => {}) // non-blocking — local delete proceeds regardless
  }

  URL.revokeObjectURL(rec.url)
  recordings.value.splice(i, 1)
}

function fmtDuration(ms) {
  const s = Math.floor(ms / 1000)
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
}

// ─── Cleanup ──────────────────────────────────────────────────────────────
onUnmounted(() => {
  if (isRecording.value) stopRecording()
  currentAudio?.pause()
  clearTimeout(uploadBannerTimer)
  recordings.value.forEach(r => URL.revokeObjectURL(r.url))
})
</script>

<style scoped>
.recorder-card {
  background: #fff;
  border: 1px solid rgba(0, 0, 0, 0.08);
  border-radius: 20px;
  overflow: hidden;
  font-family: 'DM Mono', 'Fira Code', ui-monospace, monospace;
  max-width: 400px;
}

/* ── Top / waveform ── */
.top { padding: 24px 24px 0; }
.label {
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: #aaa;
  margin-bottom: 20px;
}
.waveform { display: block; width: 100%; height: 80px; }
.divider { height: 1px; background: rgba(0, 0, 0, 0.07); margin-top: 16px; }

/* ── Error / banners ── */
.perm-error {
  margin: 12px 24px 0;
  padding: 10px 14px;
  font-size: 13px;
  color: #c0392b;
  background: #fdf0ef;
  border-radius: 10px;
}

.upload-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 8px 24px 0;
  padding: 9px 14px;
  font-size: 12px;
  border-radius: 10px;
}
.upload-banner.uploading { background: #eff6ff; color: #1d4ed8; }
.upload-banner.success   { background: #f0fdf4; color: #15803d; }
.upload-banner.error     { background: #fdf0ef; color: #c0392b; }

.slide-enter-active, .slide-leave-active { transition: opacity 0.25s, transform 0.25s; }
.slide-enter-from, .slide-leave-to { opacity: 0; transform: translateY(-4px); }

/* ── Controls ── */
.controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
}
.timer {
  font-size: 28px;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
  color: #111;
}
.timer :deep(span) { font-size: 14px; color: #aaa; margin-left: 2px; }

.btns { display: flex; gap: 10px; align-items: center; }

.btn-rec {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.15s;
}
.btn-rec:active { transform: scale(0.93); }
.btn-rec.idle { background: #ef4444; color: #fff; }
.btn-rec.recording { background: #111; border: 2px solid #ef4444; color: #ef4444; }

.btn-pause {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  border: 1px solid rgba(0, 0, 0, 0.12);
  background: transparent;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #555;
  transition: background 0.15s;
}
.btn-pause:hover { background: rgba(0, 0, 0, 0.05); }

/* ── Status row ── */
.status-row {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 0 24px 14px;
}
.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #ef4444;
  animation: blink 1s ease-in-out infinite;
}
.status-dot.paused { animation-play-state: paused; }
@keyframes blink { 0%, 100% { opacity: 1 } 50% { opacity: 0.2 } }
.status-text { font-size: 12px; color: #888; }

/* ── Recordings list ── */
.recordings { border-top: 1px solid rgba(0, 0, 0, 0.07); }
.rec-header {
  padding: 12px 24px 8px;
  font-size: 11px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: #bbb;
}
.rec-list { max-height: 220px; overflow-y: auto; }
.empty-recs { padding: 14px 24px; font-size: 13px; color: #ccc; }

.rec-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 24px;
  border-top: 1px solid rgba(0, 0, 0, 0.05);
  transition: background 0.15s;
}
.rec-item:hover { background: rgba(0, 0, 0, 0.02); }

.rec-num {
  font-size: 11px;
  color: #ccc;
  min-width: 20px;
  font-variant-numeric: tabular-nums;
}
.rec-bar {
  flex: 1;
  height: 3px;
  background: rgba(0, 0, 0, 0.07);
  border-radius: 2px;
  overflow: hidden;
}
.rec-bar-fill {
  height: 100%;
  background: #555;
  border-radius: 2px;
  transition: width 0.1s;
}
.rec-dur {
  font-size: 12px;
  color: #999;
  min-width: 36px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

/* small action buttons */
.rec-upload, .rec-play, .rec-del {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 1px solid rgba(0, 0, 0, 0.1);
  background: transparent;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.1s, color 0.1s, border-color 0.1s;
  flex-shrink: 0;
}
.rec-upload { color: #666; }
.rec-upload:hover:not(:disabled) { background: #eff6ff; color: #2563eb; border-color: #bfdbfe; }
.rec-upload.uploading { color: #2563eb; border-color: #bfdbfe; }
.rec-upload.done { color: #15803d; border-color: #bbf7d0; background: #f0fdf4; }
.rec-upload:disabled { cursor: default; }

.rec-play { color: #666; }
.rec-play:hover { background: #eff6ff; color: #2563eb; border-color: #bfdbfe; }
.rec-play.playing { background: #fef2f2; color: #dc2626; border-color: #fecaca; }

.rec-del { border-color: transparent; color: #ccc; }
.rec-del:hover { color: #ef4444; }

/* spinner */
@keyframes spin { to { transform: rotate(360deg); } }
.spin { animation: spin 0.8s linear infinite; }
</style>