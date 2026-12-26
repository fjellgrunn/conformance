use serde_json::{Value as V, json};
use std::collections::BTreeMap;
fn main() {
    let fixture: V = serde_json::from_str(include_str!(
        "../../fixtures/fjell-adaptive-v1/read-1/build-84.json"
    ))
    .unwrap();
    let mut latest: BTreeMap<&str, (&V, bool)> = BTreeMap::new();
    for step in fixture["steps"].as_array().unwrap() {
        for row in step["send"].as_array().unwrap() {
            let name = row["shard"].as_str().unwrap();
            let (prev, conflict) = latest.entry(name).or_insert((row, false));
            match row["rev"].as_u64().cmp(&prev["rev"].as_u64()) {
                std::cmp::Ordering::Greater => {
                    *prev = row;
                    *conflict = false;
                }
                std::cmp::Ordering::Less => (),
                std::cmp::Ordering::Equal => {
                    *conflict |= prev["failed"] != row["failed"]
                        || prev["total"] != row["total"]
                        || (prev["ids"].is_array()
                            && row["ids"].is_array()
                            && prev["ids"] != row["ids"]);
                    if row["ids"].is_array() {
                        *prev = row;
                    }
                }
            }
        }
        let mut count = 0;
        let mut total = 0;
        let mut complete = true;
        let mut ids = Vec::new();
        let mut gaps = Vec::new();
        for owner in fixture["owners"].as_array().unwrap() {
            let name = owner.as_str().unwrap();
            let rev = step["required"][name].as_u64().unwrap();
            let reason = match latest.get(name) {
                None => "missing",
                Some((r, _)) if r["rev"].as_u64().unwrap() > rev => "unavailable-history",
                Some((_, true)) => "disputed",
                Some((r, false)) => {
                    count += r["failed"].as_u64().unwrap();
                    if r["rev"] != rev {
                        "outdated"
                    } else {
                        total += r["total"].as_u64().unwrap();
                        if let Some(detail) = r["ids"].as_array() {
                            ids.extend(detail.iter().map(|id| json!([name, id])));
                            continue;
                        }
                        "insufficient-detail"
                    }
                }
            };
            complete &= reason == "insufficient-detail";
            gaps.push(json!([name, reason]));
        }
        assert_eq!(
            json!({"observedCount":count,"confirmedCount":complete.then_some(count),"confirmedTotal":complete.then_some(total),"ids":ids,"gaps":gaps}),
            step["expected"],
            "{}",
            step["name"]
        );
    }
    println!("Rust read-1 incremental replay passed");
}
