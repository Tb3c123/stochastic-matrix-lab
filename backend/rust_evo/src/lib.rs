mod eval;
mod wheel;

use eval::{evaluate_genome_rs, EvalOut};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList, PySet};
use wheel::{DrawStep, HeadSpec};

fn extract_arr(dict: &Bound<'_, PyDict>, key: &str, max_num: usize) -> PyResult<[f64; 56]> {
    let mut arr = [0.5f64; 56];
    if let Some(sub) = dict.get_item(key)? {
        let sub_d = sub.downcast::<PyDict>()?;
        for n in 1..=max_num.min(55) {
            if let Some(v) = sub_d.get_item(n)? { arr[n] = v.extract::<f64>()?; }
        }
    }
    Ok(arr)
}

fn eval_to_py(py: Python<'_>, ev: EvalOut) -> PyResult<Py<PyDict>> {
    let d = PyDict::new(py);
    d.set_item("fitness", ev.fitness)?;
    d.set_item("winning_draws", ev.winning_draws)?;
    d.set_item("draws_total", ev.draws_total)?;
    d.set_item("recent_6_draws", ev.recent_6_draws)?;
    d.set_item("recent_total", ev.recent_total)?;
    d.set_item("latest_6_idx", ev.latest_6_idx)?;
    d.set_item("latest_6_period", ev.latest_6_period)?;
    d.set_item("latest_6_date", ev.latest_6_date)?;
    d.set_item("hit_frequency_pct", ev.hit_frequency_pct)?;
    d.set_item("holdout_wins", ev.holdout_wins)?;
    d.set_item("holdout_total", ev.holdout_total)?;
    d.set_item("holdout_frequency_pct", ev.holdout_frequency_pct)?;
    d.set_item("max_drought", ev.max_drought)?;
    d.set_item("multi_hit_draws", 0)?;
    d.set_item("match_6", ev.match_6)?;
    d.set_item("jackpot_2", ev.jackpot_2)?;
    d.set_item("match_5", ev.match_5)?;
    d.set_item("match_4", ev.match_4)?;
    d.set_item("match_3", ev.match_3)?;
    d.set_item("funnel_6_draws", ev.funnel_6_draws)?;
    d.set_item("recent_funnel_6", ev.recent_funnel_6)?;
    d.set_item("unique_m5_draws", ev.unique_m5_draws)?;
    d.set_item("holdout_score", ev.recent_6_draws)?;

    let hs_list = PyList::empty(py);
    for hs in ev.head_stats {
        let h_d = PyDict::new(py);
        h_d.set_item("recent_m6", PySet::new(py, hs.recent_m6.iter().copied())?)?;
        h_d.set_item("m6_draws", PySet::new(py, hs.m6_draws.iter().copied())?)?;
        h_d.set_item("rec_m5", hs.rec_m5)?;
        h_d.set_item("rec_sq", hs.rec_sq)?;
        h_d.set_item("long_m5", hs.long_m5)?;
        h_d.set_item("long_sq", hs.long_sq)?;
        hs_list.append(h_d)?;
    }
    d.set_item("head_stats", hs_list)?;

    let bh = PyDict::new(py);
    bh.set_item("match_count", ev.best_hit.match_count)?;
    bh.set_item("matched_special", ev.best_hit.matched_special)?;
    bh.set_item("draw_period", ev.best_hit.draw_period)?;
    bh.set_item("draw_date", ev.best_hit.draw_date)?;
    bh.set_item("row", ev.best_hit.row.into_iter().map(|x| x as u16).collect::<Vec<u16>>())?;
    bh.set_item("winning_numbers", ev.best_hit.winning_numbers.into_iter().map(|x| x as u16).collect::<Vec<u16>>())?;
    d.set_item("best_hit", bh)?;

    let tr_list = PyList::empty(py);
    for tr in ev.traces {
        let t_d = PyDict::new(py);
        t_d.set_item("draw_period", tr.draw_period)?;
        t_d.set_item("row_masks", tr.row_masks)?;
        t_d.set_item("sp_picks", tr.sp_picks)?;
        tr_list.append(t_d)?;
    }
    d.set_item("period_traces", tr_list)?;
    Ok(d.unbind())
}

type HeadTuple = (f64, f64, f64, f64, f64, usize, usize, usize);

#[pyclass]
pub struct CompiledWindow {
    steps: Vec<DrawStep>,
    max_num: usize,
    is_power: bool,
}

#[pymethods]
impl CompiledWindow {
    #[new]
    fn new(tensors: Vec<Bound<'_, PyDict>>, max_num: usize, is_power: bool) -> PyResult<Self> {
        let mut steps = Vec::with_capacity(tensors.len());
        for t in tensors {
            let ewma = extract_arr(&t, "ewma", max_num)?;
            let ewma_fast = if t.contains("ewma_fast")? { extract_arr(&t, "ewma_fast", max_num)? } else { ewma };
            let hazard = extract_arr(&t, "hazard", max_num)?;
            let markov = extract_arr(&t, "markov", max_num)?;
            let pair = if t.contains("pair")? { extract_arr(&t, "pair", max_num)? } else { ewma };
            let sp_ranked = match t.get_item("sp_ranked")? {
                Some(v) => v.extract::<Vec<u8>>().unwrap_or_default(),
                None => Vec::new(),
            };
            steps.push(DrawStep {
                period: t.get_item("draw_period")?.map(|v| v.extract::<String>()).transpose()?.unwrap_or_default(),
                date: t.get_item("draw_date")?.map(|v| v.extract::<String>()).transpose()?.unwrap_or_default(),
                win_mask: t.get_item("win_mask")?.map(|v| v.extract::<u64>()).transpose()?.unwrap_or(0),
                win_nums: t.get_item("win_nums")?.map(|v| v.extract::<Vec<u8>>()).transpose()?.unwrap_or_default(),
                special_num: t.get_item("special_num")?.map(|v| v.extract::<Option<u8>>()).transpose()?.flatten(),
                ewma, ewma_fast, hazard, markov, pair, sp_ranked,
            });
        }
        Ok(Self { steps, max_num, is_power })
    }

    fn evaluate_batch(
        &self, py: Python<'_>, batch: Vec<(Vec<HeadTuple>, bool)>, rows_per_draw: usize, include_traces: bool,
    ) -> PyResult<Vec<Py<PyDict>>> {
        let parsed: Vec<(Vec<HeadSpec>, bool)> = batch.into_iter().map(|(hs, empty)| {
            let specs = hs.into_iter().map(|(wh, wf, wl, wm, wpr, pool_k, stride, offset)| {
                HeadSpec { wh, wf, wl, wm, wpr, pool_k, stride, offset }
            }).collect();
            (specs, empty)
        }).collect();
        let outs: Vec<EvalOut> = py.allow_threads(|| {
            parsed.iter().map(|(hs, empty)| {
                evaluate_genome_rs(hs, *empty, &self.steps, self.max_num, self.is_power, rows_per_draw, include_traces)
            }).collect()
        });
        outs.into_iter().map(|ev| eval_to_py(py, ev)).collect()
    }
}

#[pymodule]
fn astral_evo_rs(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<CompiledWindow>()?;
    Ok(())
}
