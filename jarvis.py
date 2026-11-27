from core.graph import build_graph
from voice.listener import VoiceListener
from voice.speaker import VoiceSpeaker


def main():
    print("Jarvis online. Say 'exit' to stop.\n")
    speaker = VoiceSpeaker()
    listener = VoiceListener(model_size="base")
    speaker.speak("Jarvis online sir. How can I help?")

    graph = build_graph()
    config = {"configurable": {"thread_id": "main"}}

    while True:
        user_text = listener.record_and_transcribe(duration=5)
        if not user_text:
            continue
        print(f"You: {user_text}")
        if any(w in user_text.lower() for w in ("exit", "quit", "goodbye", "stop")):
            speaker.speak("Goodbye sir.")
            break
        try:
            result = graph.invoke({"user_input": user_text, "step_results": []}, config=config)
            response = result.get("final_response", "I'm not sure what to do sir.")
            print(f"Jarvis: {response}")
            speaker.speak(response)
        except KeyboardInterrupt:
            speaker.speak("Interrupted sir.")
            break
        except Exception as e:
            msg = f"Something went wrong sir: {e}"
            print(f"Jarvis: {msg}")
            speaker.speak(msg)


if __name__ == "__main__":
    main()