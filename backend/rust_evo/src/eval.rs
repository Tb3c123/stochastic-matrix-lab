use std::collections::{BTreeMap, BTreeSet};
use crate::wheel::{build_rows_for_step, mask_from_slice, mask_to_nums, rank_balls, DrawStep, HeadSpec};

#[derive(Clone, Default)]
pub struct HeadStat {
    pub recent_m6: BTreeSet<usize>,
    pub m6_draws: BTreeSet<usize>,
    pub rec_m5: usize,
    pub rec_sq: f64,
    pub long_m5: usize,
    pub long_sq: f64,
}

pub struct BestHit {
    pub match_count: usize,
    pub matched_special: bool,
    pub draw_period: String,
    pub draw_date: String,
    pub row: Vec<u8>,
    pub winning_numbers: Vec<u8>,
}

pub struct TraceStep {
    pub draw_period: String,
    pub row_masks: Vec<u64>,
    pub sp_picks: Vec<Option<u8>>,
}

pub struct EvalOut {
    pub fitness: f64,
    pub winning_draws: usize,
    pub draws_total: usize,
    pub recent_6_draws: usize,
    pub recent_total: usize,
    pub latest_6_idx: i64,
    pub latest_6_period: String,
    pub latest_6_date: String,
    pub hit_frequency_pct: f64,
    pub holdout_wins: usize,
    pub holdout_total: usize,
    pub holdout_frequency_pct: f64,
    pub max_drought: usize,
    pub match_6: usize,
    pub jackpot_2: usize,
    pub match_5: usize,
    pub match_4: usize,
    pub match_3: usize,
    pub funnel_6_draws: usize,
    pub recent_funnel_6: usize,
    pub unique_m5_draws: usize,
    pub head_stats: Vec<HeadStat>,
    pub best_hit: BestHit,
    pub traces: Vec<TraceStep>,
}

pub fn evaluate_genome_rs(
    heads: &[HeadSpec], raw_heads_empty: bool, steps: &[DrawStep],
    max_num: usize, is_power: bool, rows_per_draw: usize, include_traces: bool,
) -> EvalOut {
    let total_draws = 1.max(steps.len());
    let z1_start = total_draws - total_draws.min(30);
    let recent_total = 1.max(total_draws - z1_start);
    let score_heads_len = if raw_heads_empty { 0 } else { heads.len() };
    let mut head_stats = vec![HeadStat::default(); 4.max(score_heads_len)];
    let (mut jp2, mut m5, mut m4, mut m3) = (0usize, 0usize, 0usize, 0usize);
    let mut funnel_score = 0.0f64;
    let (mut m6_draws, mut recent_m6, mut m5_draws, mut recent_m5, mut m4_draws) =
        (BTreeSet::new(), BTreeSet::new(), BTreeSet::new(), BTreeSet::new(), BTreeSet::new());
    let (mut funnel_6_best_k, mut recent_funnel_6) = (BTreeMap::<usize, usize>::new(), BTreeMap::<usize, usize>::new());
    let (mut latest_6_idx, mut latest_6_period, mut latest_6_date) = (-1i64, String::new(), String::new());
    let mut best_hit = BestHit { match_count: 0, matched_special: false, draw_period: String::new(), draw_date: String::new(), row: Vec::new(), winning_numbers: Vec::new() };
    let mut traces = if include_traces { Vec::with_capacity(steps.len()) } else { Vec::new() };

    for (idx, step) in steps.iter().enumerate() {
        let ranked_by_head: Vec<Vec<u8>> = heads.iter().map(|h| rank_balls(h, step, max_num)).collect();
        let (row_masks, sp_picks) = build_rows_for_step(heads, &ranked_by_head, step, max_num, is_power, rows_per_draw);
        let (win_mask, sp_target, in_rec) = (step.win_mask, step.special_num, idx >= z1_start);
        let rec_mult = 1.0 + 2.4 * (-0.06 * ((total_draws - 1 - idx) as f64)).exp();

        for hi in 0..score_heads_len {
            let ranked = &ranked_by_head[hi];
            let pk = heads[hi].pool_k.clamp(12, max_num);
            if (mask_from_slice(&ranked[..pk.min(ranked.len())]) & win_mask).count_ones() == 6 {
                funnel_6_best_k.entry(idx).and_modify(|e| *e = (*e).min(pk)).or_insert(pk);
                if in_rec { recent_funnel_6.entry(idx).and_modify(|e| *e = (*e).min(pk)).or_insert(pk); }
            }
            let fh = (mask_from_slice(&ranked[..15.min(ranked.len())]) & win_mask).count_ones();
            if fh >= 4 {
                let f_pts = ((fh - 3).pow(3) as f64) * (25.0 * rec_mult);
                funnel_score += f_pts;
                head_stats[hi].long_sq += f_pts;
                if in_rec { head_stats[hi].rec_sq += f_pts; }
            }
        }
        let hs_len = head_stats.len();
        for (r_i, (&cm, &cand_sp)) in row_masks.iter().zip(sp_picks.iter()).enumerate() {
            let mc = (cm & win_mask).count_ones() as usize;
            let m_sp = is_power && sp_target.is_some() && cand_sp == sp_target;
            let hs = &mut head_stats[(r_i / 5).min(hs_len - 1)];
            match mc {
                6 => {
                    m6_draws.insert(idx); hs.m6_draws.insert(idx);
                    latest_6_idx = idx as i64; latest_6_period = step.period.clone(); latest_6_date = step.date.clone();
                    if in_rec { recent_m6.insert(idx); hs.recent_m6.insert(idx); }
                }
                5 => {
                    m5 += 1; if m_sp { jp2 += 1; }
                    hs.long_m5 += 1; m5_draws.insert(idx);
                    if in_rec { recent_m5.insert(idx); hs.rec_m5 += 1; }
                }
                4 => { m4 += 1; m4_draws.insert(idx); }
                3 => { m3 += 1; }
                _ => {}
            }
            if mc >= best_hit.match_count {
                best_hit = BestHit { match_count: mc, matched_special: m_sp, draw_period: step.period.clone(), draw_date: step.date.clone(), row: mask_to_nums(cm, max_num), winning_numbers: step.win_nums.clone() };
            }
        }
        if include_traces { traces.push(TraceStep { draw_period: step.period.clone(), row_masks, sp_picks }); }
    }

    let (win_6_cnt, rec_6_cnt) = (m6_draws.len(), recent_m6.len());
    let uniq_m5 = m5_draws.difference(&m6_draws).count();
    let uniq_rec_m5 = recent_m5.difference(&recent_m6).count();
    let m6_score: f64 = m6_draws.iter().map(|&d_i| 5_000_000.0 * (1.0 + 3.0 * (-0.06 * ((total_draws - 1 - d_i) as f64)).exp())).sum();
    let ref_k = if is_power { 20.0 } else { 18.0 };
    let sharp = |pk: usize| -> f64 { (ref_k / (12.max(pk) as f64)).powi(2).clamp(0.35, 1.8) };
    let funnel_6_pts: f64 = recent_funnel_6.values().map(|&pk| 18_000.0 * sharp(pk)).sum::<f64>()
        + funnel_6_best_k.values().map(|&pk| 6_000.0 * sharp(pk)).sum::<f64>();
    let bridge_5_pts = ((uniq_rec_m5 as f64) * 2_500.0 + (uniq_m5 as f64) * 750.0).min(18_000.0);
    let fitness = ((m6_score + funnel_6_pts + bridge_5_pts + (m4_draws.len() as f64 * 120.0) + (m3 as f64 * 5.0) + funnel_score) * 100.0).round() / 100.0;

    EvalOut {
        fitness, winning_draws: win_6_cnt, draws_total: total_draws, recent_6_draws: rec_6_cnt, recent_total,
        latest_6_idx, latest_6_period, latest_6_date,
        hit_frequency_pct: ((win_6_cnt as f64 / total_draws as f64 * 100.0) * 100.0).round() / 100.0,
        holdout_wins: rec_6_cnt, holdout_total: recent_total,
        holdout_frequency_pct: ((rec_6_cnt as f64 / recent_total as f64 * 100.0) * 100.0).round() / 100.0,
        max_drought: total_draws - win_6_cnt, match_6: win_6_cnt, jackpot_2: jp2,
        match_5: m5, match_4: m4, match_3: m3,
        funnel_6_draws: funnel_6_best_k.len(), recent_funnel_6: recent_funnel_6.len(),
        unique_m5_draws: uniq_m5, head_stats, best_hit, traces,
    }
}
