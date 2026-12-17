#include "moodband.h"
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "messages_data.h"

void mb_init(mb_t *m) {
  memset(m, 0, sizeof *m);
  memcpy(m->w2, MB_W2, sizeof m->w2); memcpy(m->b2, MB_B2, sizeof m->b2);
  m->hr_lo = 40; m->hr_hi = 150; m->sustain_s = 60; m->countdown_s = 30; m->cooldown_s = 300;
  m->resp_armed = 1; m->scr_armed = 1; m->last_beat = -1000;
}

/* ---------- PPG: heart rate, HRV, respiration ---------- */
void mb_ppg(mb_t *m, float x) {
  if (!m->dc_init) { m->lp_a = m->lp_fast = m->lp_fast2 = m->lp_slow = x; m->dc_init = 1; }
  m->lp_fast += 0.06f * (x - m->lp_fast); m->lp_fast2 += 0.06f * (m->lp_fast - m->lp_fast2); m->lp_slow += 0.002f * (x - m->lp_slow);
  /* beat chain: remove the breathing baseline, smooth, adaptive threshold */
  m->lp_a += 0.3f * (x - m->lp_a);                 /* ~2.4 Hz low-pass */
  float s = m->lp_a - m->lp_fast2;                  /* band-pass ~0.5-2.4 Hz */
  m->amp_max = fmaxf(m->amp_max * 0.996f, s);
  /* beat = local maximum above 35% of the recent peak, 300 ms refractory */
  if (m->ppg_n > 100 && m->prev_s > 0.35f * m->amp_max && m->prev_s >= m->prev2_s && m->prev_s > s &&
      (m->ppg_n - 1 - m->last_beat) > (int)(0.3f * MB_PPG_HZ) && m->n_beats < MB_MAX_BEATS) {
    m->beats[m->n_beats++] = m->ppg_n - 1; m->last_beat = m->ppg_n - 1;
  }
  m->prev2_s = m->prev_s; m->prev_s = s;
  /* respiration = slow baseline wander (0.016-0.2 Hz band), rising zero crossings with hysteresis */
  float r = m->lp_fast2 - m->lp_slow;
  if (m->ppg_n > 500) {
    if (m->resp_armed && r > 0.01f * m->amp_max) { m->resp_cross++; m->resp_armed = 0; }
    else if (!m->resp_armed && r < -0.01f * m->amp_max) m->resp_armed = 1;
  }
  m->ppg_n++;
}

/* ---------- GSR: tonic level and phasic responses ---------- */
void mb_gsr(mb_t *m, float us) {
  m->gsr_sum += us; m->gsr_n++;
  if (m->gsr_n == 1) m->gsr_tonic = us;
  m->gsr_tonic += 0.02f * (us - m->gsr_tonic);
  float ph = us - m->gsr_tonic;
  if (m->scr_refrac > 0) m->scr_refrac--;
  if (m->scr_armed && ph > 0.05f && m->scr_refrac == 0) { m->scr_count++; m->scr_armed = 0; m->scr_refrac = MB_GSR_HZ; }
  else if (!m->scr_armed && ph < 0.02f) m->scr_armed = 1;
}

void mb_slow(mb_t *m, float c, float g) { m->temp_sum += c; m->motion_sum += fabsf(g); m->slow_n++; }

int mb_window(mb_t *m, mb_features_t *f) {
  memset(f, 0, sizeof *f);
  float ibi[MB_MAX_BEATS]; int n = 0;
  for (int i = 1; i < m->n_beats; i++) {
    float d = (float)(m->beats[i] - m->beats[i - 1]) / MB_PPG_HZ;
    if (d > 0.33f && d < 1.5f) ibi[n++] = d;
  }
  if (n >= 8 && m->gsr_n > 0 && m->slow_n > 0) {
    float mean = 0, ss = 0; for (int i = 0; i < n; i++) mean += ibi[i]; mean /= n;
    for (int i = 1; i < n; i++) { float d = (ibi[i] - ibi[i - 1]) * 1000.f; ss += d * d; }
    f->hr_bpm = 60.f / mean; f->rmssd_ms = sqrtf(ss / (n - 1));
    f->resp_rpm = m->resp_cross * 60.f / MB_WINDOW_S;
    f->scl_us = m->gsr_sum / m->gsr_n; f->scr_per_min = m->scr_count * 60.f / MB_WINDOW_S;
    f->skin_temp_c = m->temp_sum / m->slow_n; f->motion_g = m->motion_sum / m->slow_n; f->valid = 1;
  }
  m->n_beats = 0; m->ppg_n = 0; m->last_beat = -1000; m->resp_cross = 0; /* keep filter state, restart window */
  m->gsr_sum = 0; m->gsr_n = 0; m->scr_count = 0; m->temp_sum = m->motion_sum = 0; m->slow_n = 0;
  return f->valid;
}

/* ---------- baseline + classifier ---------- */
static void to_vec(const mb_features_t *f, float v[7]) {
  v[0] = f->hr_bpm; v[1] = f->rmssd_ms; v[2] = f->resp_rpm; v[3] = f->scl_us; v[4] = f->scr_per_min; v[5] = f->skin_temp_c; v[6] = f->motion_g;
}
void mb_baseline_add(mb_t *m, const mb_features_t *f) {
  if (!f->valid || m->base_n >= MB_BASELINE_WINDOWS) return;
  float v[7]; to_vec(f, v); m->base_n++;
  for (int i = 0; i < 7; i++) m->base[i] += (v[i] - m->base[i]) / m->base_n;
}
int mb_baseline_ready(const mb_t *m) { return m->base_n >= MB_BASELINE_WINDOWS; }

static void hidden(const float *x, float *h) {
  for (int j = 0; j < MB_NH; j++) {
    float a = MB_B1[j]; for (int i = 0; i < MB_NF; i++) a += MB_W1[j * MB_NF + i] * x[i];
    h[j] = a > 0 ? a : 0;
  }
}
static void head(const float *w2, const float *b2, const float *h, float *p) {
  float mx = -1e30f;
  for (int c = 0; c < MB_NC; c++) { float a = b2[c]; for (int j = 0; j < MB_NH; j++) a += w2[c * MB_NH + j] * h[j]; p[c] = a; if (a > mx) mx = a; }
  float s = 0; for (int c = 0; c < MB_NC; c++) { p[c] = expf(p[c] - mx); s += p[c]; }
  for (int c = 0; c < MB_NC; c++) p[c] /= s;
}
int mb_forward(const float *x, float probs[MB_NC]) { float h[MB_NH]; hidden(x, h); head(MB_W2, MB_B2, h, probs); return 0; }

static void normalise(const mb_t *m, const mb_features_t *f, float x[7]) {
  float v[7]; to_vec(f, v); for (int i = 0; i < 7; i++) x[i] = (v[i] - m->base[i]) / MB_SCALE[i];
}
int mb_classify(mb_t *m, const mb_features_t *f, float probs[MB_NC]) {
  if (!f->valid || !mb_baseline_ready(m)) return MB_UNSURE;
  float x[7], h[MB_NH]; normalise(m, f, x); hidden(x, h); head(m->w2, m->b2, h, probs);
  int best = 0; for (int c = 1; c < MB_NC; c++) if (probs[c] > probs[best]) best = c;
  return probs[best] >= 0.5f ? best : MB_UNSURE;
}
float mb_learn(mb_t *m, const mb_features_t *f, int y, float lr) {
  float x[7], h[MB_NH], p[MB_NC]; normalise(m, f, x); hidden(x, h); head(m->w2, m->b2, h, p);
  for (int c = 0; c < MB_NC; c++) {
    float g = p[c] - (c == y ? 1.f : 0.f);
    for (int j = 0; j < MB_NH; j++) m->w2[c * MB_NH + j] -= lr * g * h[j];
    m->b2[c] -= lr * g;
  }
  return -logf(fmaxf(p[y], 1e-7f));
}
const char *mb_message(mb_t *m, int cls) {
  if (cls < 0 || cls >= MB_NC) return "Not sure yet. Tap to say how you feel.";
  return MB_MSGS[cls][m->msg_idx[cls]++ % MB_MSG_N[cls]];
}
int mb_log_row(char *buf, size_t n, long t, const mb_features_t *f, int cls, float conf, int rating) {
  static const char *names[] = {"calm", "happy", "angry", "afraid", "sad"};
  return snprintf(buf, n, "%ld,%s,%.2f,%d,%.1f,%.1f,%.1f,%.2f,%.1f,%.2f,%.3f", t, cls >= 0 ? names[cls] : "unsure", conf, rating,
                  f->hr_bpm, f->rmssd_ms, f->resp_rpm, f->scl_us, f->scr_per_min, f->skin_temp_c, f->motion_g);
}

/* ---------- health safety: user-visible countdown, then notify the paired phone ---------- */
void mb_safety_set_notify(mb_t *m, mb_notify_fn fn, void *ctx) { m->notify = fn; m->notify_ctx = ctx; }
void mb_safety_cancel(mb_t *m) { if (m->safe == MB_SAFE_PENDING) { m->safe = MB_SAFE_COOLDOWN; m->safe_cool_s = 0; } }
void mb_safety_update(mb_t *m, float dt, int worn, const mb_features_t *f) {
  int abn = worn && f->motion_g < 0.15f && (!f->valid || f->hr_bpm < m->hr_lo || f->hr_bpm > m->hr_hi);
  switch (m->safe) {
  case MB_SAFE_NORMAL:
    m->safe_abn_s = abn ? m->safe_abn_s + dt : 0;
    if (m->safe_abn_s >= m->sustain_s) { m->safe = MB_SAFE_PENDING; m->safe_pend_s = 0; }
    break;
  case MB_SAFE_PENDING:
    m->safe_pend_s += dt;
    if (m->safe_pend_s >= m->countdown_s) {
      m->safe = MB_SAFE_SENT; m->safe_cool_s = 0;
      if (m->notify) m->notify(m->notify_ctx, !f->valid ? "no pulse detected" : f->hr_bpm < m->hr_lo ? "heart rate very low" : "heart rate very high");
    }
    break;
  default:
    m->safe_cool_s += dt;
    if (m->safe_cool_s >= m->cooldown_s) { m->safe = MB_SAFE_NORMAL; m->safe_abn_s = 0; }
  }
}
