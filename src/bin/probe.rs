use fjell_bridge::{MemoryStore, Store, advance, pack, plan, rollback, unpack, verify};
use fjell_contracts::{audit, compare, facts};
use fjell_graph_planner::{execute, memory};
use fjell_schema::{domain, identity, item, project, snapshot};
use fjell_sync::{checkout, edit, reconcile, start};
use fjell_time::{as_of, history, snapshot_at, timeline};
use serde_json::{Value as V, json};
use std::collections::HashMap;
fn read(n: &str) -> V {
    serde_json::from_str(&std::fs::read_to_string(format!("fixtures/{n}.json")).unwrap()).unwrap()
}
fn case(v: &V) -> bool {
    let n = v["fixture"].as_str().unwrap();
    let mut d = read(n);
    let mut rows = read(&format!("{n}-items"));
    let schema = v["op"] == "domain";
    let path = v["path"].as_array().unwrap();
    if !path.is_empty() {
        let mut cursor = if schema { &mut d } else { &mut rows };
        for p in path {
            cursor = if let Some(i) = p.as_u64() {
                &mut cursor[i as usize]
            } else {
                &mut cursor[p.as_str().unwrap()]
            };
        }
        *cursor = v["value"].clone();
    }
    domain(&d).is_ok_and(|def| schema || snapshot(&def, &rows).is_ok())
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let ledger = domain(&read("ledger"))?;
    let cup = domain(&read("cup"))?;
    let rows = read("ledger-items");
    let accepted = read("cases")
        .as_array()
        .unwrap()
        .iter()
        .map(case)
        .collect::<Vec<_>>();
    let mut bad = rows[2].clone();
    bad["events"]["updated"]["at"] = json!("2026-11-02T24:00:00.000Z");
    let end_of_day = item(&ledger, &bad).is_ok();
    let tokens = rows
        .as_array()
        .unwrap()
        .iter()
        .map(|r| identity(&r["key"]).unwrap())
        .collect::<Vec<_>>();
    let view = project(&ledger, &rows[2], "summary")?;
    let transferred = read("cup-transfer");
    let mut wrong = transferred.clone();
    for (i, row) in wrong
        .as_array_mut()
        .unwrap()
        .iter_mut()
        .filter(|r| r["key"]["kt"] == "appearance")
        .take(2)
        .enumerate()
    {
        row["goals"] = json!(i);
    }
    let answers = json!({"ledger":facts(&ledger,&rows,&read("ledger-contract"))?,"cup":facts(&cup,&transferred,&read("cup-contract"))?,"credit":audit(&cup,&wrong,&read("cup-contract"))?,"diff":compare(&cup,&read("cup-items"),&transferred)?});
    let doc = pack(&ledger, &rows)?;
    let mut store = MemoryStore::new("fixture", &[]);
    let p = plan(&ledger, &json!(unpack(&ledger, &doc)?), &store.read()?)?;
    let mut progress = vec![];
    loop {
        let state = advance(&p, &mut store, progress.last(), 2)?;
        let done = state["complete"] == true;
        progress.push(state);
        if done {
            break;
        }
    }
    let head = store.read()?;
    let transfer = json!({"doc":doc,"plan":p,"progress":progress,"head":head,"report":verify(&p,&head)?,"restored":rollback(&p,&mut store,progress.last().unwrap())?});
    let mut graphs = json!({});
    for n in ["ledger", "cup"] {
        let d = domain(&read(n))?;
        let mut reader = memory(&d, &read(&format!("{n}-items")), |_| true)?;
        graphs[n] = execute(
            &d,
            &read(&format!("{n}-readers")),
            &read(&format!("{n}-query")),
            &mut reader,
            &json!({}),
        )?;
    }
    let f = read("offline");
    let grant = &f["grant"];
    let mut server = start(&cup, grant["scope"].as_str().unwrap(), &f["record"])?;
    let mut seen = HashMap::new();
    let mut receipts = vec![];
    for op in f["steps"].as_array().unwrap() {
        seen.insert(
            server["revision"].as_u64().unwrap(),
            checkout(&cup, &server, grant)?,
        );
        let request = edit(
            &seen[&op["base"].as_u64().unwrap()],
            op["id"].as_str().unwrap(),
            &op["changes"],
        )?;
        let mut access = grant.clone();
        access["mode"] = op.get("mode").cloned().unwrap_or_else(|| json!("strict"));
        let mut result = reconcile(&cup, &server, &request, &access, "2026-07-01T00:00:00.000Z")?;
        server = result.as_object_mut().unwrap().remove("next").unwrap();
        receipts.push(result);
    }
    let probe = read("replay");
    let mut decimal = rows[2].clone();
    decimal["amountMinor"] = probe["amountMinor"].clone();
    decimal["key"]["pk"] = probe["pk"].clone();
    let return_path = execute(
        &ledger,
        &read("ledger-readers"),
        &probe["query"],
        &mut memory(&ledger, &rows, |_| true)?,
        &json!({}),
    )?;
    let mut damaged = server.clone();
    damaged["receipts"][0]["outcome"]["revision"] = json!(server["revision"].as_u64().unwrap() + 1);
    let corrupt = match checkout(&cup, &damaged, grant) {
        Ok(_) => "accepted".to_owned(),
        Err(e) => e.to_string(),
    };
    let replay =
        json!({"normalized":item(&ledger,&decimal)?,"returnPath":return_path,"corrupt":corrupt});
    let f = read("history");
    let scope = f["scope"].as_str().unwrap();
    let h = history(&ledger, scope, &f["events"])?;
    let known = "2026-11-07T00:00:00.000Z";
    let mut amounts = vec![];
    for q in f["queries"].as_array().unwrap() {
        let r = as_of(
            &ledger,
            &h,
            scope,
            &f["key"],
            q["effective"].as_str().unwrap(),
            q["knownAt"].as_str().unwrap(),
        )?;
        amounts.push(r["amountMinor"].clone());
    }
    let times = json!({"amounts":amounts,"segments":timeline(&ledger,&h,scope,&f["key"],"2026-11-01T00:00:00.000Z","2026-11-12T00:00:00.000Z",known)?,"rows":snapshot_at(&ledger,&h,scope,"2026-11-10T00:00:00.000Z",known)?});
    println!(
        "{}",
        json!({"accepted":accepted,"replay":replay,"endOfDay":end_of_day,"tokens":tokens,"view":view,"answers":answers,"transfer":transfer,"graphs":graphs,"server":server,"receipts":receipts,"times":times})
    );
    Ok(())
}
