import argparse
import json
from pathlib import Path
from .sample import sample
from .storage import load
from .service import analyze, markdown
from .v2_storage import load_v2, load_request
from .v2_sample import demo_data, demo_request
from .v2_service import compare, review, trends, markdown_v2
from datetime import datetime


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("sample")
    generate.add_argument("--output", default="outputs/synthetic.json")
    report = commands.add_parser("analyze")
    report.add_argument("game_id")
    report.add_argument("--data")
    report.add_argument("--output-dir", default="outputs")
    demo=commands.add_parser("v2-demo")
    demo.add_argument("--output-dir",default="outputs")
    v3=commands.add_parser("v3-demo")
    v3.add_argument("--db",default="work/v3-demo.sqlite3")
    v3.add_argument("--output-dir",default="outputs")
    for name in ("schedule-review","saved-review","plan-summary"):
        command=commands.add_parser(name)
        command.add_argument("--data")
        command.add_argument("--db",default="work/plans.sqlite3")
        command.add_argument("--output-dir",default="outputs")
        if name=="schedule-review": command.add_argument("--input",required=True)
        else:
            command.add_argument("--team",required=True)
            command.add_argument("--as-of",required=True)
            if name=="saved-review": command.add_argument("--game-id",required=True)
            else: command.add_argument("--season",required=True)
    for name in ("scenario","review","trends"):
        command=commands.add_parser(name)
        command.add_argument("--data")
        command.add_argument("--output-dir",default="outputs")
        if name in ("scenario","review"): command.add_argument("--input",required=True)
        if name in ("review","trends"): command.add_argument("--as-of",required=True)
        if name=="review":
            command.add_argument("--game-id",required=True)
            command.add_argument("--plan",choices=("baseline","alternative"),default="baseline")
        if name=="trends":
            command.add_argument("--season",required=True)
            command.add_argument("--team",required=True)
    args = parser.parse_args()
    if args.command == "sample":
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(sample().model_dump_json(indent=2), encoding="utf-8")
    elif args.command=="analyze":
        result = analyze(load(args.data), args.game_id)
        dest = Path(args.output_dir)
        dest.mkdir(parents=True, exist_ok=True)
        (dest/f"{args.game_id}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
        (dest/f"{args.game_id}.md").write_text(markdown(result),encoding="utf-8")
    elif args.command=="v2-demo":
        dest=Path(args.output_dir);dest.mkdir(parents=True,exist_ok=True)
        data=demo_data()
        (dest/"synthetic-v2.json").write_text(data.model_dump_json(indent=2),encoding="utf-8")
        for name,request in (("scenario-input",demo_request(data)),("review-plan",demo_request(data,("S11",))),
                             ("review-plan-complete",demo_request(data,("S09",)))):
            (dest/f"{name}.json").write_text(request.model_dump_json(indent=2),encoding="utf-8")
        save_v2(dest,"scenario-comparison",compare(data,demo_request(data)))
        save_v2(dest,"postgame-review",review(data,demo_request(data,("S11",)),"S11",data.coverage_end))
        save_v2(dest,"postgame-review-complete",review(data,demo_request(data,("S09",)),"S09",data.coverage_end,"alternative"))
        save_v2(dest,"season-trends",trends(data,"2026-27","A",data.coverage_end))
    elif args.command in ("v3-demo","schedule-review","saved-review","plan-summary"):
        from .v3_models import ScheduleQuery
        from .v3_demo import run_demo, export_result
        from .v3_service import load_v3, schedule_review, saved_review, season_summary
        from .plan_store import PlanStore
        if args.command=="v3-demo": run_demo(args.db,args.output_dir)
        else:
            data=load_v3(args.data)
            if args.command=="schedule-review":
                result=schedule_review(data,ScheduleQuery.model_validate_json(Path(args.input).read_text(encoding="utf-8")))
                name="v3-schedule-review"
            elif args.command=="saved-review":
                result=saved_review(data,PlanStore(args.db),args.game_id,args.team,datetime.fromisoformat(args.as_of));name="v3-postgame-review"
            else:
                result=season_summary(data,PlanStore(args.db),args.season,args.team,datetime.fromisoformat(args.as_of));name="v3-season-summary"
            export_result(args.output_dir,name,result)
    else:
        data=load_v2(args.data)
        if args.command=="scenario": result=compare(data,load_request(args.input));name="scenario-comparison"
        elif args.command=="review":
            result=review(data,load_request(args.input),args.game_id,datetime.fromisoformat(args.as_of),args.plan);name="postgame-review"
        else: result=trends(data,args.season,args.team,datetime.fromisoformat(args.as_of));name="season-trends"
        save_v2(Path(args.output_dir),name,result)


def save_v2(dest,name,result):
    dest.mkdir(parents=True,exist_ok=True)
    (dest/f"{name}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    (dest/f"{name}.md").write_text(markdown_v2(result),encoding="utf-8")


if __name__ == "__main__":
    main()
