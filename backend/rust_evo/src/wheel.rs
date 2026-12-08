#[derive(Clone, Copy)]
pub struct HeadSpec {
    pub wh: f64, pub wf: f64, pub wl: f64, pub wm: f64, pub wpr: f64,
    pub pool_k: usize, pub stride: usize, pub offset: usize,
}

pub struct DrawStep {
    pub period: String, pub date: String, pub win_mask: u64,
    pub win_nums: Vec<u8>, pub special_num: Option<u8>,
    pub ewma: [f64; 56], pub ewma_fast: [f64; 56],
    pub hazard: [f64; 56], pub markov: [f64; 56], pub pair: [f64; 56],
    pub sp_ranked: Vec<u8>,
}

#[inline]
pub fn mask_from_slice(nums: &[u8]) -> u64 {
    nums.iter().fold(0u64, |acc, &n| acc | (1u64 << (n as u32)))
}

pub fn mask_to_nums(mask: u64, max_num: usize) -> Vec<u8> {
    (1..=max_num).filter(|&n| ((mask >> n) & 1) == 1).map(|n| n as u8).collect()
}

pub fn rank_balls(h: &HeadSpec, s: &DrawStep, max_num: usize) -> Vec<u8> {
    let mut scored: Vec<(f64, u8)> = (1..=max_num)
        .map(|n| (h.wh * s.ewma[n] + h.wf * s.ewma_fast[n] + h.wl * s.hazard[n] + h.wm * s.markov[n] + h.wpr * s.pair[n], n as u8))
        .collect();
    scored.sort_by(|a, b| b.0.total_cmp(&a.0).then_with(|| a.1.cmp(&b.1)));
    scored.into_iter().map(|x| x.1).collect()
}

fn fill_tail(mut mask: u64, mut cnt: usize, full: &[u8], all: &[u64], start: usize) -> u64 {
    let flen = full.len();
    for k in 0..flen {
        if cnt == 6 { break; }
        let c = full[(start + k) % flen];
        if ((mask >> c) & 1) == 0 {
            let trial = mask | (1u64 << c);
            if cnt < 5 || !all.contains(&trial) { mask = trial; cnt += 1; }
        }
    }
    mask
}

pub fn wheel_row_from_funnel(funnel: &[u8], full: &[u8], local: &[u64], all: &[u64], start: usize, stride: usize, max_ov: u32) -> u64 {
    let n = funnel.len();
    let (mut mask, mut cnt) = (0u64, 0usize);
    for j in 0..(n * 2) {
        if cnt == 6 { break; }
        let c = funnel[(start + j * stride) % n];
        if ((mask >> c) & 1) == 1 { continue; }
        let trial = mask | (1u64 << c);
        let cap = if j < n { max_ov } else { 5.min(max_ov + 1) };
        if local.iter().all(|&pm| (trial & pm).count_ones() <= cap) && (cnt < 5 || !all.contains(&trial)) {
            mask = trial; cnt += 1;
        }
    }
    fill_tail(mask, cnt, full, all, start)
}

pub fn sniper_closure_row(funnel: &[u8], full: &[u8], all: &[u64], slot: usize, stride: usize, offset: usize) -> u64 {
    let n = funnel.len();
    let core_span = if slot == 0 { 8.min(n) } else { 12.max((n * 2) / 3).min(n) };
    let core_step = if slot == 0 { 1 } else { 2.max(stride / 2) };
    let (mut mask, mut cnt) = (0u64, 0usize);
    for ci in 0..4 {
        let c = funnel[(offset + slot + ci * core_step) % core_span];
        if ((mask >> c) & 1) == 0 { mask |= 1u64 << c; cnt += 1; }
    }
    for j in 0..(n * 2) {
        if cnt == 6 { break; }
        let c = funnel[(offset + slot * 2 + j * stride + 3) % n];
        if ((mask >> c) & 1) == 1 { continue; }
        let trial = mask | (1u64 << c);
        if cnt < 5 || !all.contains(&trial) { mask = trial; cnt += 1; }
    }
    fill_tail(mask, cnt, full, all, 0)
}

pub fn covering_outer_row(funnel: &[u8], full: &[u8], all: &[u64], stride: usize, offset: usize) -> u64 {
    let n = funnel.len();
    let outer = if full.len() > n && (full.len().min(n + 14) - n) >= 3 { &full[n..full.len().min(n + 14)] } else { full };
    let (mut mask, mut cnt) = (0u64, 0usize);
    for i in 0..(n * 2) {
        if cnt >= 3 { break; }
        let c = funnel[(offset * 2 + i * stride) % n];
        if ((mask >> c) & 1) == 0 { mask |= 1u64 << c; cnt += 1; }
    }
    let o_step = 2.max(stride / 2);
    for j in 0..(outer.len() * 2) {
        if cnt == 6 { break; }
        let c = outer[(offset + j * o_step) % outer.len()];
        if ((mask >> c) & 1) == 0 {
            let trial = mask | (1u64 << c);
            if cnt < 5 || !all.contains(&trial) { mask = trial; cnt += 1; }
        }
    }
    fill_tail(mask, cnt, full, all, 0)
}

#[inline]
fn pick_sp(sp_ranked: &[u8], cm: u64, r_idx: usize) -> Option<u8> {
    let n = sp_ranked.len();
    if n == 0 { return Some(1); }
    let off = r_idx % 8;
    for i in off..n { if ((cm >> sp_ranked[i]) & 1) == 0 { return Some(sp_ranked[i]); } }
    for i in 0..off.min(n) { if ((cm >> sp_ranked[i]) & 1) == 0 { return Some(sp_ranked[i]); } }
    Some(1)
}

pub fn build_rows_for_step(
    heads: &[HeadSpec], ranked_by_head: &[Vec<u8>], step: &DrawStep,
    max_num: usize, is_power: bool, rows_per_draw: usize,
) -> (Vec<u64>, Vec<Option<u8>>) {
    let (mut row_masks, mut sp_picks) = (Vec::with_capacity(rows_per_draw), Vec::with_capacity(rows_per_draw));
    let per_head = 1.max(rows_per_draw / 1.max(heads.len()));
    for (h_idx, h) in heads.iter().enumerate() {
        let ranked = &ranked_by_head[h_idx];
        let pk = h.pool_k.clamp(12, max_num);
        let funnel = &ranked[..pk];
        let stride = if h.stride == 0 { 5 } else { h.stride };
        let mut head_masks = Vec::with_capacity(per_head);
        for p_idx in 0..per_head {
            let cm = if p_idx == 2 && h_idx >= 2 {
                covering_outer_row(funnel, ranked, &row_masks, stride, h.offset)
            } else if p_idx < 3 {
                wheel_row_from_funnel(funnel, ranked, &head_masks, &row_masks, (h.offset + p_idx * stride + h_idx * 3) % pk, stride, 3)
            } else {
                sniper_closure_row(funnel, ranked, &row_masks, p_idx - 3, stride, h.offset)
            };
            head_masks.push(cm);
            row_masks.push(cm);
            sp_picks.push(if is_power { pick_sp(&step.sp_ranked, cm, sp_picks.len()) } else { None });
            if row_masks.len() >= rows_per_draw { return (row_masks, sp_picks); }
        }
    }
    let ranked0 = &ranked_by_head[0];
    let f0 = &ranked0[..24.min(max_num).min(ranked0.len())];
    while row_masks.len() < rows_per_draw {
        let r_i = row_masks.len();
        let tail = if r_i >= 3 { &row_masks[(r_i - 3)..] } else { &row_masks[..] };
        let cm = wheel_row_from_funnel(f0, ranked0, tail, &row_masks, r_i * 3, 5, 4);
        row_masks.push(cm);
        sp_picks.push(if is_power { pick_sp(&step.sp_ranked, cm, r_i) } else { None });
    }
    (row_masks, sp_picks)
}
