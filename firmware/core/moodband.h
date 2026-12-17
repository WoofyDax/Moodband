/* Moodband core: portable C99, no dynamic memory. Runs on the target MCU and on a PC (tests). */
#ifndef MOODBAND_H
#define MOODBAND_H
#include <stddef.h>
#include "model_weights.h"

#define MB_PPG_HZ 50
#define MB_GSR_HZ 10
#define MB_WINDOW_S 30
#define MB_MAX_BEATS 128
#define MB_BASELINE_WINDOWS 10 /* 5 minutes of calm */

enum { MB_CALM, MB_HAPPY, MB_ANGRY, MB_AFRAID, MB_SAD, MB_UNSURE = -1 };

typedef struct { float hr_bpm, rmssd_ms, resp_rpm, scl_us, scr_per_min, skin_temp_c, motion_g; int valid; } mb_features_t;

typedef enum { MB_SAFE_NORMAL, MB_SAFE_PENDING, MB_SAFE_SENT, MB_SAFE_COOLDOWN } mb_safety_state_t;
typedef void (*mb_notify_fn)(void *ctx, const char *reason);

typedef struct {
  /* PPG chain */
  int dc_init; float prev2_s, prev_s, dc, sm[5], lp_a, lp_fast, lp_fast2, lp_slow, resp_prev, amp_max; int sm_i, ppg_n, last_beat, resp_cross, resp_armed;
  int beats[MB_MAX_BEATS], n_beats;
  /* GSR chain */
  float gsr_sum, gsr_tonic, gsr_prev_ph; int gsr_n, scr_count, scr_armed, scr_refrac;
  /* slow channels */
  float temp_sum, motion_sum; int slow_n;
  /* baseline + personalised head */
  float base[7]; int base_n;
  float w2[MB_NC * MB_NH], b2[MB_NC]; int msg_idx[MB_NC];
  /* safety */
  mb_safety_state_t safe; float safe_abn_s, safe_pend_s, safe_cool_s;
  float hr_lo, hr_hi, sustain_s, countdown_s, cooldown_s;
  mb_notify_fn notify; void *notify_ctx;
} mb_t;

void mb_init(mb_t *m);
void mb_ppg(mb_t *m, float sample);           /* call at MB_PPG_HZ */
void mb_gsr(mb_t *m, float microsiemens);     /* call at MB_GSR_HZ */
void mb_slow(mb_t *m, float skin_c, float motion_g); /* call at 1 Hz */
int  mb_window(mb_t *m, mb_features_t *f);    /* after MB_WINDOW_S: returns 1 if valid, resets window */
void mb_baseline_add(mb_t *m, const mb_features_t *f); /* feed calm windows */
int  mb_baseline_ready(const mb_t *m);
int  mb_classify(mb_t *m, const mb_features_t *f, float probs[MB_NC]); /* class or MB_UNSURE */
float mb_learn(mb_t *m, const mb_features_t *f, int true_class, float lr); /* manual override; returns loss */
const char *mb_message(mb_t *m, int cls);
int  mb_log_row(char *buf, size_t n, long t_s, const mb_features_t *f, int cls, float conf, int self_rating);
void mb_safety_set_notify(mb_t *m, mb_notify_fn fn, void *ctx);
void mb_safety_update(mb_t *m, float dt_s, int worn, const mb_features_t *f);
void mb_safety_cancel(mb_t *m);               /* user pressed "I'm fine" */
int  mb_forward(const float *x, float probs[MB_NC]); /* stock model on normalised input, for tests */
#endif
