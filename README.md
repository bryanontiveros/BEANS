# BEANS 🫘

BEANS is a small AI assistant that runs on my own computer, plus two experiments testing how well its model answers questions.

It uses [Qwen3 4B](https://ollama.com/library/qwen3), an existing open-weight model, through [Ollama](https://ollama.com). I did not create or train the model.

**About me:** I'm a beginner learning Python and AI. I built this with help from AI coding tools (ChatGPT and Claude). I'm sharing it to show what I'm learning, including what didn't work.

## Main finding

In my 100-question test, the model left 30 answers unfinished. Giving those questions one retry with a higher length limit raised the Fast mode score from **69 to 92 out of 100**. The retries took an extra 38.4 minutes, on top of 46.4 minutes for the first run.

Most of the lost points came from answers that never finished, not from finished answers that were wrong.

## Run the assistant

You need Python 3 and Ollama. There are no Python packages to install.

```bash
ollama pull qwen3:4b
python3 beans.py
```

Ollama must be running before you start BEANS.

| Command | What it does |
|---|---|
| `/fast` | Asks the model to answer without thinking first (default) |
| `/think` | Lets the model think before answering |
| `/research` | Same as `/think`, but also shows the reasoning |
| `/new` | Clears the conversation |
| `/bye` | Quits |

Chats are saved in `history.json` in the folder you run BEANS from. That file is private, so `.gitignore` keeps it out of this repository.

## The experiments

### Method

- **Model:** Qwen3 4B on a MacBook Pro (M1 Pro, 16GB RAM)
- **Questions:** 100 total, 20 in each of 5 groups: math, logic, Python, everyday problems and following instructions. They come from 25 question patterns with 4 versions each.
- **Scoring:** the answer must match exactly. Capital letters are ignored only in the logic group. An unfinished answer counts as wrong.
- **Settings:** temperature 0 and a fixed seed, to keep answers as repeatable as possible
- **v0.33:** asked all 100 questions in Fast mode and Think mode, with a limit of 2,048 tokens per answer. (Tokens are the small pieces of text a model reads and writes.)
- **v0.34:** retried only the 30 unfinished answers in each mode, once each, with a limit of 4,096 tokens. All other answers kept their original scores.
- **Goal for v0.34:** finish at least 95 of the 100 questions

### Results

| | Fast: before | Fast: after | Think: before | Think: after |
|---|---:|---:|---:|---:|
| Correct | 69/100 | **92/100** | 70/100 | **92/100** |
| Finished | 70/100 | **95/100** | 70/100 | **94/100** |
| Time | 46.4 min | +38.4 min | 47.3 min | +39.1 min |
| 95% goal | | Met | | Missed by 1 |

Correct answers by group, out of 20:

| Group | Fast: before | Fast: after | Think: before | Think: after |
|---|---:|---:|---:|---:|
| Math | 20 | 20 | 20 | 20 |
| Logic | 19 | 20 | 19 | 20 |
| Everyday | 18 | 20 | 19 | 20 |
| Python | 7 | 17 | 7 | 17 |
| Instructions | 5 | 15 | 5 | 15 |

Every question and score is in [`results/scores.csv`](results/scores.csv).

### What I learned

- **Unfinished answers hid what the model could do.** In Fast mode, 69 of the 70 answers that finished the first time were correct.
- **The length limit was the main problem.** Across both modes, 49 of the 60 retries finished, and 48 of those needed more than the original 2,048 tokens.
- **Fast and Think were almost the same.** On the 69 questions that both modes finished the first time, every answer was identical. The model often wrote out its reasoning even in Fast mode, so this test doesn't really compare thinking with not thinking.
- **The model struggled with single letters.** Asked to uppercase the last letter of "garden", it answered "gardenN".
- **Better scores cost time.** In Fast mode, 38.4 extra minutes fixed 23 answers, or about 1.7 minutes for each one.

## Limitations

- **It's a small test.** It used one model on one computer, and the 100 questions are variations on 25 patterns. The results may not apply to other questions or models.
- **Each setup ran once.** I haven't measured how much scores change from run to run.
- **Only unfinished answers got a second chance.** This is not the same as running all 100 questions again with the higher limit.
- **The first run didn't record why answers stopped.** The retry data points strongly to the length limit, but I can't confirm it for each question.
- **Exact scoring is strict.** A good answer in the wrong format is marked wrong.

## Repeat the experiments

With Ollama running:

```bash
python3 experiments/beans_v033.py
python3 experiments/beans_v034.py
```

Run them in that order. On my computer, the first took about 1.5 hours and the second about 1.3 hours. You can stop with Control+C and run the same file again to continue. Results are saved in a `BEANS_results` folder in your home folder. Your scores may differ a little.

I don't publish the raw output because it contains long reasoning text from the model. In `scores.csv`, the answer is left blank when the model didn't finish.

## Next steps

- Turn thinking off fully and compare the two modes again
- Run each setup several times
- Compare one long attempt with a short attempt plus a retry
- Write more varied questions
- Find out whether the model can stay as accurate in less time

## Files

```
BEANS/
├── README.md
├── beans.py              Chat assistant (v0.32)
├── .gitignore
├── experiments/
│   ├── beans_v033.py     100 questions, both modes
│   └── beans_v034.py     Retries unfinished answers
└── results/
    ├── scores.csv        Every question, answer and score
    ├── v033_results.txt  First run summary
    └── v034_results.txt  Retry summary
```
