import argparse
from ingestion import DocxIngester
from parser import SOPParser
from builder import BPMNBuilder
from generator import BPMNGenerator


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--input",  required=True)
    args.add_argument("--output", required=True)
    args = args.parse_args()

    lines  = DocxIngester().ingest(args.input)
    nodes  = SOPParser().parse(lines)
    graph  = BPMNBuilder().build(nodes)
    BPMNGenerator().generate(graph, args.output)
    print(f"Done → {args.output}")


if __name__ == "__main__":
    main()
