# Input Timeout Approach - Implementation Notes

## Current Implementation

The dashboard now has a 10-second timeout mechanism that works as follows:

### How It Works:

1. **When user input starts**:
   - `input_active` flag is set to `True`
   - `last_input_time` is set to current time
   - Auto-refresh is paused (won't update display)

2. **During the 10-second window**:
   - Display refresh checks `input_active` flag
   - If flag is `True` and less than 10 seconds have passed, refresh is skipped
   - User can type their command without interruption

3. **After 10 seconds of inactivity**:
   - Display refresh detects that more than 10 seconds have passed
   - Sets `prompt_cleared` flag to `True`
   - Clears `input_active` flag to allow refresh
   - Display refreshes (clearing the old prompt)

4. **When input finally completes**:
   - Main loop checks `prompt_cleared` flag
   - If prompt was cleared, ignores the input and continues loop
   - This re-displays the dashboard with a fresh prompt

### Key Variables:

- `input_active`: Pauses refresh while True
- `last_input_time`: Timestamp when input started
- `input_timeout`: 10 seconds (configurable)
- `prompt_cleared`: Indicates if timeout occurred and prompt was cleared

### Benefits:

✅ Prevents accidental commands from stale prompts
✅ Auto-refresh resumes after timeout
✅ Dashboard stays clean and up-to-date
✅ Works on Windows (doesn't require select() or signal handling)

### Trade-offs:

- User might see prompt disappear if they're typing slowly
- Input is lost if timeout occurs (but this prevents accidental execution)
- Simple implementation that works across platforms
