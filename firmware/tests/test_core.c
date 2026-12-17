#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../core/moodband.h"
#include "test_vectors.h"
static int fails;
#define CHECK(c, ...) do { if (!(c)) { printf("FAIL: " __VA_ARGS__); printf("\n"); fails++; } else printf("ok:   " __VA_ARGS__), printf("\n"); } while (0)
static unsigned rs = 1; static float rnd(void) { rs = rs * 1664525u + 1013904223u; return ((rs >> 8) & 0xffff) / 65535.f - 0.5f; }

/* one 30 s window of synthetic sensor data at the given physiology */
static void window(mb_t *m, mb_features_t *f, float hr, float resp_hz, float scl, int scr_events, float temp, float motion, float hrv_ms) {
  float t_beat = 0; float next = 60.f / hr;
  for (int i = 0; i < MB_PPG_HZ * MB_WINDOW_S; i++) {
    float t = (float)i / MB_PPG_HZ;
    if (t >= next) { t_beat = next; next += 60.f / hr + hrv_ms / 1000.f * (rnd() * 2); }
    float ph = (t - t_beat) / 0.35f; float pulse = ph < 1 ? sinf(3.14159f * ph) : 0;
    mb_ppg(m, 100 + 3 * sinf(6.2832f * resp_hz * t) + 10 * pulse * pulse + 0.2f * rnd());
  }
  for (int i = 0; i < MB_GSR_HZ * MB_WINDOW_S; i++) {
    float t = (float)i / MB_GSR_HZ, v = scl;
    for (int k = 0; k < scr_events; k++) { float c = 3.f + k * (MB_WINDOW_S - 6.f) / (scr_events > 1 ? scr_events - 1 : 1); v += 0.6f * expf(-(t - c) * (t - c) / 1.5f); }
    mb_gsr(m, v + 0.005f * rnd());
  }
  for (int i = 0; i < MB_WINDOW_S; i++) mb_slow(m, temp, motion);
  if (getenv("MB_DEBUG")) { printf("      [dbg hr=%.0f beats=%d:", hr, m->n_beats); for (int i = 0; i < m->n_beats && i < 14; i++) printf(" %d", m->beats[i]); printf("]\n"); }
  mb_window(m, f);
}
static int g_alerts; static char g_reason[64];
static void on_alert(void *c, const char *r) { (void)c; g_alerts++; snprintf(g_reason, sizeof g_reason, "%s", r); }

int main(void) {
  mb_t m; mb_init(&m); mb_features_t f;
  /* 1. model parity with the Python (scikit-learn) probabilities */
  float worst = 0;
  for (int i = 0; i < TV_N; i++) { float p[MB_NC]; mb_forward(&TV_X[i * MB_NF], p); for (int c = 0; c < MB_NC; c++) worst = fmaxf(worst, fabsf(p[c] - TV_P[i * MB_NC + c])); }
  CHECK(worst < 1e-3f, "C model matches Python on %d vectors (max diff %.2e)", TV_N, worst);

  /* 2. signal processing recovers known physiology */
  window(&m, &f, 72, 0.25f, 5, 3, 33.5f, 0.05f, 20);
  CHECK(f.valid, "window valid");
  CHECK(fabsf(f.hr_bpm - 72) < 3, "heart rate %.1f (true 72)", f.hr_bpm);
  CHECK(fabsf(f.resp_rpm - 15) < 3, "respiration %.1f rpm (true 15)", f.resp_rpm);
  CHECK(fabsf(f.scl_us - 5.1f) < 0.4f, "skin conductance level %.2f uS", f.scl_us);
  CHECK(fabsf(f.scr_per_min - 6) <= 2, "skin conductance responses %.1f/min (true 6)", f.scr_per_min);
  CHECK(fabsf(f.skin_temp_c - 33.5f) < 0.01f, "skin temperature %.2f", f.skin_temp_c);
  { mb_t d; mb_init(&d); mb_features_t g; for (int i = 0; i < MB_PPG_HZ * 5; i++) mb_ppg(&d, 100); mb_slow(&d, 33, 0); mb_gsr(&d, 5);
    CHECK(!mb_window(&d, &g), "flat (no pulse) signal is rejected"); }

  /* 3. baseline calibration then classification of stressed vs calm */
  mb_init(&m);
  for (int i = 0; i < MB_BASELINE_WINDOWS; i++) { window(&m, &f, 70, 0.22f, 4, 2, 33.5f, 0.04f, 30); mb_baseline_add(&m, &f); }
  CHECK(mb_baseline_ready(&m), "baseline ready after %d calm windows", MB_BASELINE_WINDOWS);
  float p[MB_NC]; int cls;
  window(&m, &f, 71, 0.22f, 4.1f, 2, 33.5f, 0.04f, 30); cls = mb_classify(&m, &f, p);
  CHECK(cls == MB_CALM, "calm window -> class %d (p=%.2f)", cls, cls >= 0 ? p[cls] : 0);
  window(&m, &f, 100, 0.35f, 10, 7, 32.0f, 0.06f, 8); cls = mb_classify(&m, &f, p);
  printf("      features hr %.0f rmssd %.0f resp %.0f scl %.1f scr %.0f t %.1f | base hr %.0f rmssd %.0f resp %.0f\n", f.hr_bpm, f.rmssd_ms, f.resp_rpm, f.scl_us, f.scr_per_min, f.skin_temp_c, m.base[0], m.base[1], m.base[2]);
  CHECK(cls == MB_AFRAID || cls == MB_ANGRY, "high-arousal window -> %d (p=%.2f)", cls, cls >= 0 ? p[cls] : 0);
  CHECK(strlen(mb_message(&m, cls)) > 10, "message: %s", mb_message(&m, cls));

  /* 4. edge learning: user keeps correcting this physiology to "sad" */
  window(&m, &f, 66, 0.2f, 3.2f, 1, 33.0f, 0.03f, 30);
  float l0 = mb_learn(&m, &f, MB_SAD, 0.0f), l1 = 0;
  for (int i = 0; i < 60; i++) l1 = mb_learn(&m, &f, MB_SAD, 0.05f);
  CHECK(l1 < l0 && l1 < 0.5f, "online learning lowers loss %.3f -> %.3f", l0, l1);
  CHECK(mb_classify(&m, &f, p) == MB_SAD, "after corrections the same input is classified sad");

  /* 5. check-in log row */
  char row[160]; int n = mb_log_row(row, sizeof row, 1234, &f, MB_SAD, 0.8f, 4);
  CHECK(n > 20 && strncmp(row, "1234,sad,0.80,4,", 16) == 0, "log row: %s", row);

  /* 6. safety countdown: alerts only after sustained abnormal + 30 s with no cancel */
  mb_init(&m); mb_safety_set_notify(&m, on_alert, NULL); g_alerts = 0;
  mb_features_t bad = {0}; bad.valid = 1; bad.hr_bpm = 170; bad.motion_g = 0.02f;
  for (int s = 0; s < 59; s++) mb_safety_update(&m, 1, 1, &bad);
  CHECK(m.safe == MB_SAFE_NORMAL, "no countdown before 60 s sustained");
  for (int s = 0; s < 25; s++) mb_safety_update(&m, 1, 1, &bad);
  CHECK(m.safe == MB_SAFE_PENDING && g_alerts == 0, "countdown running, nothing sent yet");
  for (int s = 0; s < 10; s++) mb_safety_update(&m, 1, 1, &bad);
  CHECK(g_alerts == 1 && strstr(g_reason, "very high"), "alert sent once: %s", g_reason);
  for (int s = 0; s < 100; s++) mb_safety_update(&m, 1, 1, &bad);
  CHECK(g_alerts == 1, "no repeat alerts during cooldown");
  mb_init(&m); mb_safety_set_notify(&m, on_alert, NULL); g_alerts = 0;
  for (int s = 0; s < 75; s++) mb_safety_update(&m, 1, 1, &bad);
  mb_safety_cancel(&m); for (int s = 0; s < 60; s++) mb_safety_update(&m, 1, 1, &bad);
  CHECK(g_alerts == 0, "pressing cancel stops the alert");
  mb_init(&m); mb_safety_set_notify(&m, on_alert, NULL); g_alerts = 0; bad.motion_g = 0.8f;
  for (int s = 0; s < 200; s++) mb_safety_update(&m, 1, 1, &bad);
  CHECK(g_alerts == 0, "high motion (exercise) never triggers");
  for (int s = 0; s < 200; s++) mb_safety_update(&m, 1, 0, &bad);
  CHECK(g_alerts == 0, "device not worn never triggers");

  printf("%s (%d failures)\n", fails ? "FAILED" : "ALL PASSED", fails); return fails != 0;
}
