# CSV analyst

Drop in a CSV file and get its shape, column types, missing values, statistics, correlations and charts. No API key and no install: it runs in a [PillDrops](https://pilldrops.com) sandbox with Python, pandas and matplotlib already in it.

[![Run on PillDrops](https://img.shields.io/badge/Run%20on-PillDrops-111?style=for-the-badge)](https://pilldrops.com/run?repo=pilldrops-oss/csv-analyst)

![CSV analyst report](screenshot.png)

## Run it

1. Click **Run on PillDrops** and sign in. The deploy page opens with this repo and its settings filled in.
2. Click **Create sandbox**, then open the preview.
3. Drop a CSV, or click **Try the sample data**.

Your file goes only to your own sandbox, which is an isolated machine that you delete when you are done.

## What it costs

The sandbox has 2 vCPU and 1 GB of memory, which costs about **$0.12 per hour** while it runs, billed per second. New accounts start with a free trial that covers this many times over. See [pricing](https://pilldrops.com/pricing).

## How it works

`pilldrops.json` tells PillDrops which template to use (`code-interpreter`), how to start the app (`python3 app.py`) and which port to show (8000). The app is one file, `app.py`: a small web server that reads the CSV with pandas and draws charts with matplotlib.

## Run it on your own machine

```sh
pip install pandas matplotlib
python3 app.py   # http://localhost:8000
```

## License

MIT
