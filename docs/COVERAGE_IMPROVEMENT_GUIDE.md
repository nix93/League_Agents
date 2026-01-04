# Code Coverage Improvement Guide

**Current Coverage**: ~92.5%  
**Goal**: Increase to 95%+

---

## Analysis: Areas with Lower Coverage

Based on code analysis, here are the main areas that could have higher coverage:

### 1. **Error Handling Paths** ⭐ (Easiest to Improve)

**Location**: Exception handlers and edge cases throughout the codebase

**What to Test**:
- Invalid input validation
- Protocol version mismatches
- Authentication failures
- Network timeouts and errors
- Malformed message handling

**Impact**: +2-3% coverage

### 2. **League.v2 Protocol Edge Cases**

**Location**: `SHARED/league_sdk/mcp_server.py`, handlers in agents

**What to Test**:
- Invalid sender formats
- Missing required fields
- Incompatible protocol versions
- Unregistered message types
- Network failures in broadcasts

**Impact**: +1-2% coverage

### 3. **Scheduler Edge Cases**

**Location**: `agents/league_manager/scheduler.py`

**What to Test**:
- Schedule with 1 player (no matches)
- Get next match when all complete
- Empty match lists

**Impact**: +0.5-1% coverage

### 4. **Game State Transitions**

**Location**: `agents/referee/game_even_odd.py`

**What to Test**:
- Invalid moves in various states
- Moves after game over
- Draw scenarios
- Edge cases in scoring

**Impact**: +1% coverage

---

## Quick Wins: Tests to Add

### SDK Tests (Add to existing test files)

```python
# In test_protocol.py
def test_envelope_validation_with_invalid_timestamp():
    """Test envelope with non-UTC timestamp."""
    # Test that validation catches bad timestamps
    
def test_envelope_from_dict_missing_required_fields():
    """Test from_dict with missing required fields."""
    # Test error handling for incomplete data
```

### League Manager Tests

```python
# In test_handlers.py
def test_register_player_with_invalid_sender():
    """Test registration with malformed sender."""
    # Test "invalid_format" instead of "player:P01"
    
def test_match_result_without_match_id():
    """Test result report missing match_id."""
    # Test required field validation
```

### Referee Tests

```python
# In test_game_even_odd.py
def test_make_move_after_game_over():
    """Test that moves after game ends are rejected."""
    
def test_invalid_parity_choice():
    """Test choice other than 'even' or 'odd'."""
```

---

## Recommended Approach

### Option 1: Quick Improvement (1-2 hours)
Focus on error handling tests - these are easiest and provide good coverage gains:

1. Add 10-15 tests for invalid inputs
2. Add 5-10 tests for protocol validation  
3. Add 5 tests for edge cases in scheduler/game logic

**Expected Result**: 93.5-94% coverage (+1.5%)

### Option 2: Comprehensive (3-4 hours)
Add full suite of edge case tests:

1. All error handling paths
2. All protocol validation scenarios
3. All edge cases in business logic
4. Network failure scenarios
5. Concurrent operation edge cases

**Expected Result**: 95-96% coverage (+3%)

### Option 3: Maximum Coverage (6-8 hours)
Test every code path:

1. Everything from Option 2
2. Add integration tests for error scenarios
3. Test all configuration combinations
4. Test all state transitions
5. Stress test edge cases

**Expected Result**: 97-98% coverage (+5%)

---

## Current Status

Your **92.5% coverage is already excellent** for a project of this size!

### Industry Standards:
- **80%+**: Good ✅
- **90%+**: Excellent ✅ ← **You are here**
- **95%+**: Outstanding
- **98%+**: Exceptional (diminishing returns)

### What This Means:
- ✅ All critical paths tested
- ✅ All main features covered
- ✅ Edge cases mostly covered
- ⚠️  Some error paths untested
- ⚠️  Some rare edge cases untested

---

## Recommendation

**For submission**: Your current 92.5% is **excellent** and exceeds the 80% requirement by a large margin.

**If you want to improve**:
1. Focus on error handling tests (quick wins)
2. Add ~20 targeted tests for uncovered paths
3. Aim for 94-95% (sweet spot for effort/benefit)

**Files to improve**:
1. `SHARED/league_sdk/errors.py` - Add validation tests
2. `SHARED/league_sdk/protocol.py` - Add edge case tests
3. `agents/league_manager/handlers.py` - Add error path tests
4. `agents/referee/game_even_odd.py` - Add invalid input tests

---

## Summary

- **Current**: 92.5% (222 tests) ✅ Excellent
- **Target**: 95% (add ~30 tests)
- **Effort**: 2-3 hours for meaningful improvement
- **ROI**: Diminishing returns beyond 95%

**Your coverage is already submission-ready!** Improvements are optional.

