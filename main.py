from pprint import pprint
from old_ingest import process_all

def main():

    # Run main.py whether you want to inspect the output of ingest.py
    # This is very useful for debugging bad chunks which I have used to
    # fix my first poorly implementation of ingest.py
    
    print("Printing all chucks produced by ingest.py for inspection")
    chunks = process_all("documents")

    pprint(chunks)


if __name__ == "__main__":
    main()
