"""Practise an interview:  python 3_mock_interview.py "junior web developer" """
import sys

from helper import ask, run, text_of

RULES = """You are interviewing someone for this job: {job}. Ask one question at a time, the way a kind interviewer would.
After each answer, say in one sentence what was good, in one sentence what would make it stronger, then ask the next question.
Be honest: if an answer is weak, say so kindly. When you see FINISH, give three short notes on the whole interview and stop."""
PRACTICE = ["Hello, and thanks for coming. Tell me about something you built and are proud of.",
            "Good, you named a real project. Say what changed for the people who used it. Next: what do you do when you're stuck on a bug?",
            "I like that you ask for help early. Add how long you try first. Next: how would you make a slow page faster?"]
END = "1. You gave real examples. Keep that.\n2. Add numbers: how many people, how much faster.\n3. Slow down before you answer."


class Interview:
    def __init__(self, job):
        self.rules, self.history = RULES.format(job=job), []

    def say(self, message):
        practice = END if message == "FINISH" else PRACTICE[min(len(self.history) // 2, len(PRACTICE) - 1)]
        self.history.append({"role": "user", "content": message})
        content = ask(self.history, practice, system=self.rules)
        self.history.append({"role": "assistant", "content": content})  # Claude remembers nothing, so we keep the whole talk.
        return text_of(content)


def main():
    interview = Interview(sys.argv[1] if len(sys.argv) > 1 else "junior web developer")
    print("Interviewer:", interview.say("I'm ready. Please begin."))
    while True:
        try:
            answer = input("\nYou (press Enter to finish): ").strip()
        except EOFError:
            answer = ""
        print("\nInterviewer:", interview.say(answer or "FINISH"))
        if not answer:
            break


if __name__ == "__main__":
    run(main)
