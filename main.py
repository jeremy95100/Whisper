from custom_tkinter_app import App
from transcription import Transcription

def main():
    """Main function."""
    transcription = Transcription()
    app = App(transcription)
    app.mainloop()

if __name__ == "__main__":
    main()