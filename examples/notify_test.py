from winotify import Notification

# Build a Windows toast notification (the pop-up in the bottom-right corner).
toast = Notification(
    app_id="Personal Assistant",    # name shown on the pop-up
    title="Reminder",               # bold first line
    msg="This is a test notification from your assistant.",  # body text
    duration="short",               # stays on screen for a few seconds
)

toast.show()  # display it
print("Notification sent. Check the bottom-right corner of your screen.")