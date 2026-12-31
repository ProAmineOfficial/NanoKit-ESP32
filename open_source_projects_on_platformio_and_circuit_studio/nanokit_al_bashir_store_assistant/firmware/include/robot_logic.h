// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - the behaviour of the robot as one state machine.
//
// Pure logic, no pin access. Every call of step() takes what the firmware knows right now and returns what the
// robot shows and where the head should look. Nothing in here waits: each state has a time limit.
//
//   - One greeting per approach: after a greeting the person must leave, and a quiet time must pass, before the
//     next one. A sweep of the head is not a visitor.
//   - The head does not scan while someone is listened to, answered or spoken to.
//   - The microphone is used only after the talk button, never while muted, and for a bounded time.
//   - A privacy or safety indication wins over any expression.
//   - Expressions are the robot's own state. It never guesses how a person feels.
// A reply from the gateway or a line of text can ask for a phrase or an expression. It can never set a pin: the
// head angle leaves this file as a request that motion_limiter.h still clamps.
#pragma once

#include <stdint.h>

namespace bashir {

enum class State : uint8_t { Boot, OwnerSetup, Idle, Scan, Approach, Greet, Listening, Thinking, Speaking, Waiting, Offline, Muted, AfterHours, Fault };
enum class Expression : uint8_t { Happy, Curious, Attentive, Thinking, Talking, Sleepy, Concerned, Hot, Dizzy, PlayfulFrown, MicMuted, Fault };
enum class Light : uint8_t { Off, Idle, Welcome, Listening, Thinking, Speaking, MicMuted, Warm, Attention, Fault };
enum class Phrase : uint8_t { None, Welcome, PressToTalk, MicMuted, Offline, Timeout, TiltMild, Rotation, Recovered, PlaceStable, AfterHours };

struct RobotConfig {
  uint32_t bootMs = 1500, greetMaxMs = 6000, listenMaxMs = 8000, thinkMaxMs = 10000, speakMaxMs = 20000, waitMaxMs = 30000;
  uint32_t greetCooldownMs = 60000;      // quiet time between two greetings
  uint32_t scanEveryMs = 25000;          // an occasional look around, not a continuous sweep
  uint32_t scanDwellMs = 1800;           // time per sector: the head settles before a reading is believed
  uint32_t offlineNoteMs = 4000;
};

struct RobotInputs {
  uint32_t nowMs = 0;
  bool setupDone = true;         // the owner finished the private first setup
  bool afterHours = false;
  bool fault = false;            // a fault that stops interaction (not a missing optional sensor)
  bool micMuted = false;         // the physical mute switch
  bool talkPressed = false;      // true for one step when the talk button goes down
  bool talkHeld = false;
  bool presenceArrived = false;  // one step: a stable presence appeared (presence_logic.h)
  bool presenceDeparted = false; // one step: the person counts as gone
  bool present = false;
  uint8_t presenceSector = 1;
  bool gatewayOnline = false;    // the optional PC service answers
  bool questionArrived = false;  // one step: a typed question reached the gateway (no microphone involved)
  bool replyReady = false;       // one step: a reply arrived
  bool playbackDone = false;     // one step: the reply was shown or played to the end
  bool panInhibited = false;     // the base is tilted, or motion is switched off
  bool warm = false;             // sustained warm ambient reading
  bool dizzy = false;            // the base was just rotated
  bool tilted = false;
  bool severeTilt = false;       // tipped far: the owner confirms before the head may move again
};

struct RobotOutputs {
  State state = State::Boot;
  Expression expression = Expression::Sleepy;
  Light light = Light::Off;
  Phrase phrase = Phrase::None;  // one-shot: say or show this now
  bool phraseNew = false;
  bool wantCapture = false;      // the microphone may run (never when muted)
  bool scanning = false;
  float panTargetDeg = 0.0f;
  uint32_t greetings = 0;
};

class Robot {
 public:
  explicit Robot(RobotConfig config = RobotConfig()) : c_(config) {}
  const RobotOutputs &outputs() const { return out_; }
  State state() const { return out_.state; }

  const RobotOutputs &step(const RobotInputs &in) {
    out_.phraseNew = false;
    out_.phrase = Phrase::None;
    if (!started_) { started_ = true; enter(State::Boot, in.nowMs); lastScanMs_ = in.nowMs; }
    if (in.presenceDeparted) departedSinceGreeting_ = true;

    // ---- conditions that win over everything ------------------------------------------------------------------
    if (in.fault) { if (out_.state != State::Fault) enter(State::Fault, in.nowMs); return finish(in); }
    if (out_.state == State::Fault) enter(State::Idle, in.nowMs);
    if (!in.setupDone && out_.state != State::Boot) { if (out_.state != State::OwnerSetup) enter(State::OwnerSetup, in.nowMs); return finish(in); }
    if (in.setupDone && out_.state == State::OwnerSetup) enter(State::Idle, in.nowMs);
    if (in.afterHours) {
      if (out_.state != State::AfterHours) enter(State::AfterHours, in.nowMs);
      if (in.talkPressed) say(Phrase::AfterHours);                           // the button is answered, the microphone stays off
      return finish(in);
    }
    if (out_.state == State::AfterHours) enter(State::Idle, in.nowMs);

    const uint32_t inState = in.nowMs - enteredMs_;
    switch (out_.state) {
      case State::Boot:
        if (inState >= c_.bootMs) enter(in.setupDone ? State::Idle : State::OwnerSetup, in.nowMs);
        break;
      case State::Idle:
      case State::Scan:
        if (in.talkPressed) { startTalk(in); break; }                       // the button also serves a person the sensor missed
        if (typed(in)) break;
        if (in.presenceArrived || (in.present && out_.state == State::Idle && !greetedThisPresence_)) { approach(in); break; }
        if (out_.state == State::Idle && !in.present && !in.panInhibited && in.nowMs - lastScanMs_ >= c_.scanEveryMs) { enter(State::Scan, in.nowMs); scanStep_ = 0; break; }
        if (out_.state == State::Scan) {
          if (in.panInhibited) { enter(State::Idle, in.nowMs); lastScanMs_ = in.nowMs; break; }
          const uint8_t step = static_cast<uint8_t>(inState / c_.scanDwellMs);
          if (step >= 4) { enter(State::Idle, in.nowMs); lastScanMs_ = in.nowMs; }
          else scanStep_ = step;
        }
        break;
      case State::Approach:
        if (in.presenceDeparted) { enter(State::Idle, in.nowMs); break; }
        if (inState >= c_.scanDwellMs / 2) {                                // the head has turned towards the person
          const bool mayGreet = departedSinceGreeting_ && (lastGreetMs_ == 0 || in.nowMs - lastGreetMs_ >= c_.greetCooldownMs);
          greetedThisPresence_ = true;
          if (mayGreet) { enter(State::Greet, in.nowMs); say(Phrase::Welcome); ++out_.greetings; lastGreetMs_ = in.nowMs ? in.nowMs : 1; departedSinceGreeting_ = false; }
          else enter(State::Waiting, in.nowMs);
        }
        break;
      case State::Greet:
        if (in.talkPressed) { startTalk(in); break; }
        if (typed(in)) break;
        if (in.playbackDone || inState >= c_.greetMaxMs) { enter(State::Waiting, in.nowMs); say(Phrase::PressToTalk); }
        break;
      case State::Waiting:
        if (in.talkPressed) { startTalk(in); break; }
        if (typed(in)) break;
        if (in.presenceDeparted || inState >= c_.waitMaxMs) enter(State::Idle, in.nowMs);
        break;
      case State::Muted:
        if (!in.micMuted && in.talkPressed) { startTalk(in); break; }
        if (inState >= c_.offlineNoteMs) enter(State::Waiting, in.nowMs);
        break;
      case State::Listening:
        if (in.micMuted) { enter(State::Muted, in.nowMs); say(Phrase::MicMuted); break; }   // muting ends a capture at once
        if (!in.talkHeld || inState >= c_.listenMaxMs) {
          if (in.gatewayOnline) enter(State::Thinking, in.nowMs);
          else { enter(State::Offline, in.nowMs); say(Phrase::Offline); }
        }
        break;
      case State::Thinking:
        if (in.replyReady) { enter(State::Speaking, in.nowMs); break; }
        if (!in.gatewayOnline) { enter(State::Offline, in.nowMs); say(Phrase::Offline); break; }
        if (inState >= c_.thinkMaxMs) { enter(State::Speaking, in.nowMs); say(Phrase::Timeout); }
        break;
      case State::Speaking:
        if (in.playbackDone || inState >= c_.speakMaxMs) enter(State::Waiting, in.nowMs);
        break;
      case State::Offline:
        if (in.talkPressed) { startTalk(in); break; }
        if (inState >= c_.offlineNoteMs) enter(State::Waiting, in.nowMs);
        break;
      default:
        break;
    }
    if (in.presenceDeparted) greetedThisPresence_ = false;
    return finish(in);
  }

 private:
  void enter(State next, uint32_t nowMs) { out_.state = next; enteredMs_ = nowMs; }
  void say(Phrase phrase) { out_.phrase = phrase; out_.phraseNew = true; }
  // A question typed on the page: the robot shows that it is thinking. The microphone stays off.
  bool typed(const RobotInputs &in) {
    if (!in.questionArrived || !in.gatewayOnline) return false;
    enter(State::Thinking, in.nowMs);
    return true;
  }
  void approach(const RobotInputs &in) { sector_ = in.presenceSector; enter(State::Approach, in.nowMs); }
  void startTalk(const RobotInputs &in) {
    if (in.micMuted) { enter(State::Muted, in.nowMs); say(Phrase::MicMuted); return; }
    enter(State::Listening, in.nowMs);
  }
  const RobotOutputs &finish(const RobotInputs &in) {
    const State s = out_.state;
    out_.wantCapture = s == State::Listening && !in.micMuted;
    out_.scanning = s == State::Scan;
    // Where the head should look. While someone is attended to it stays on their sector; it never scans then.
    if (s == State::Scan) out_.panTargetDeg = scanStep_ == 0 ? 30.0f : scanStep_ == 1 ? 0.0f : scanStep_ == 2 ? -30.0f : 0.0f;
    else if (s == State::Approach || s == State::Greet || s == State::Waiting || s == State::Listening || s == State::Thinking || s == State::Speaking || s == State::Muted || s == State::Offline)
      out_.panTargetDeg = sector_ == 0 ? 30.0f : sector_ == 2 ? -30.0f : 0.0f;
    else out_.panTargetDeg = 0.0f;

    Expression face = Expression::Happy;
    Light light = Light::Idle;
    switch (s) {
      case State::Boot: face = Expression::Sleepy; light = Light::Off; break;
      case State::OwnerSetup: face = Expression::Attentive; light = Light::Thinking; break;
      case State::Idle: face = Expression::Happy; light = Light::Idle; break;
      case State::Scan: face = Expression::Curious; light = Light::Idle; break;
      case State::Approach: face = Expression::Curious; light = Light::Welcome; break;
      case State::Greet: face = Expression::Happy; light = Light::Welcome; break;
      case State::Waiting: face = Expression::Attentive; light = Light::Idle; break;
      case State::Listening: face = Expression::Attentive; light = Light::Listening; break;
      case State::Thinking: face = Expression::Thinking; light = Light::Thinking; break;
      case State::Speaking: face = Expression::Talking; light = Light::Speaking; break;
      case State::Offline: face = Expression::Concerned; light = Light::Attention; break;
      case State::Muted: face = Expression::MicMuted; light = Light::MicMuted; break;
      case State::AfterHours: face = Expression::Sleepy; light = Light::Off; break;
      case State::Fault: face = Expression::Fault; light = Light::Fault; break;
    }
    // The robot's own condition, shown when it is not busy with a person.
    const bool busy = s == State::Listening || s == State::Thinking || s == State::Speaking;
    if (!busy && s != State::Fault && s != State::Muted) {
      if (in.tilted) { face = Expression::Concerned; light = Light::Attention; }
      else if (in.dizzy) face = Expression::Dizzy;
      else if (in.warm) { face = Expression::Hot; light = Light::Warm; }
    }
    // What the robot says about its own base: once when it starts to lean, once when it is turned by hand, once
    // when it stands again. It describes how it stands. It never names a cause.
    const bool quietState = s == State::Fault || s == State::AfterHours || s == State::OwnerSetup || s == State::Boot;
    if (!busy && !quietState && !out_.phraseNew) {
      if (in.tilted && in.severeTilt && !saidSevere_) { say(Phrase::PlaceStable); saidLeaning_ = saidSevere_ = true; }   // a lean that grew: said once more, as a request
      else if (in.tilted && !saidLeaning_) { say(Phrase::TiltMild); saidLeaning_ = true; }
      else if (in.dizzy && !in.tilted && !saidTurned_) { say(Phrase::Rotation); saidTurned_ = true; }
      else if (!in.tilted && !in.dizzy && (saidLeaning_ || saidTurned_)) { say(Phrase::Recovered); saidLeaning_ = saidSevere_ = saidTurned_ = false; }
    }
    // Privacy wins over every expression: a muted microphone is always visible.
    if (in.micMuted && s != State::Fault) { light = Light::MicMuted; if (!busy) face = Expression::MicMuted; }
    out_.expression = face;
    out_.light = light;
    return out_;
  }

  RobotConfig c_;
  RobotOutputs out_;
  bool started_ = false;
  bool departedSinceGreeting_ = true;    // nobody was greeted yet, so the first approach may be
  bool greetedThisPresence_ = false;
  bool saidLeaning_ = false, saidSevere_ = false, saidTurned_ = false;
  uint32_t enteredMs_ = 0, lastGreetMs_ = 0, lastScanMs_ = 0;
  uint8_t sector_ = 1, scanStep_ = 0;
};

inline const char *stateName(State s) {
  static const char *const names[] = {"boot", "owner-setup", "idle", "scan", "approach", "greet", "listening", "thinking", "speaking", "waiting", "offline", "muted", "after-hours", "fault"};
  return names[static_cast<uint8_t>(s)];
}
inline const char *expressionName(Expression e) {
  static const char *const names[] = {"happy", "curious", "attentive", "thinking", "talking", "sleepy", "concerned", "hot", "dizzy", "playful-frown", "mic-muted", "fault"};
  return names[static_cast<uint8_t>(e)];
}
inline const char *lightName(Light l) {
  static const char *const names[] = {"off", "idle", "welcome", "listening", "thinking", "speaking", "mic-muted", "warm", "attention", "fault"};
  return names[static_cast<uint8_t>(l)];
}
inline const char *phraseName(Phrase p) {
  static const char *const names[] = {"none", "welcome", "press-to-talk", "mic-muted", "offline", "timeout", "tilt-mild", "rotation", "recovered", "place-stable", "after-hours"};
  return names[static_cast<uint8_t>(p)];
}

}  // namespace bashir
