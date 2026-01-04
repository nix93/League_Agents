# Product Requirements Document (PRD)
## MCP Multi-Agent League System

**Author**: Nitay C.  
**Date**: December 31, 2025  
**Version**: 1.0  
**Status**: Final for Submission

---

## 1. Executive Summary

### 1.1 Product Overview

The MCP Multi-Agent League System is a distributed software platform that enables autonomous AI agents to participate in competitive game leagues using the Model Context Protocol (MCP). The system orchestrates matches, manages standings, and provides a framework for adding new games without modifying the core protocol.

### 1.2 Product Vision

Create a flexible, extensible league management system that demonstrates distributed agent coordination, protocol design, and game-agnostic architecture suitable for educational and research purposes.

### 1.3 Success Metrics

- ✅ All agents can register and authenticate successfully
- ✅ Complete round-robin tournament execution
- ✅ Accurate standings calculation and persistence
- ✅ Support for at least one game type (Even/Odd)
- ✅ 100% test pass rate with >90% code coverage
- ✅ Zero data loss during normal operation
- ✅ Support for both JSON-RPC 2.0 and League.v2 protocols

---

## 2. Target Users

### 2.1 Primary Users

1. **Researchers** - Study multi-agent systems and game theory
2. **Students** - Learn distributed systems and protocol design
3. **Developers** - Extend system with new games and strategies

### 2.2 User Personas

**Persona 1: Academic Researcher**
- **Name**: Dr. Sarah Chen
- **Goal**: Study emergent behavior in competitive multi-agent systems
- **Needs**: Easy to configure leagues, access to match data, ability to add custom games
- **Pain Points**: Complex setup, lack of observability, difficulty extending system

**Persona 2: Computer Science Student**
- **Name**: Alex Martinez
- **Goal**: Learn distributed systems concepts through hands-on implementation
- **Needs**: Clear documentation, comprehensive examples, working test suite
- **Pain Points**: Unclear architecture, missing documentation, hard to debug

**Persona 3: AI Developer**
- **Name**: Jamie Thompson
- **Goal**: Develop and test game-playing strategies
- **Needs**: Simple agent interface, flexible strategy implementation, performance metrics
- **Pain Points**: Tight coupling to specific games, lack of testing tools

---

## 3. Product Requirements

### 3.1 Functional Requirements

#### FR-1: Agent Registration and Authentication
**Priority**: P0 (Critical)  
**Description**: Agents must be able to register with the league and receive authentication tokens.

**Requirements**:
- FR-1.1: Players can register by providing player ID, display name, and league ID
- FR-1.2: Referees can register by providing referee ID, supported games, and display name
- FR-1.3: System generates unique authentication tokens (format: `tok_{type}_{hash}`)
- FR-1.4: Tokens expire after configurable TTL (default: 24 hours)
- FR-1.5: System validates tokens on every authenticated request
- FR-1.6: Duplicate registrations are rejected with appropriate error message

**Acceptance Criteria**:
- ✅ Registration returns token within 1 second
- ✅ Token validation takes <100ms
- ✅ All authenticated operations require valid token
- ✅ Expired tokens are rejected

#### FR-2: Match Scheduling
**Priority**: P0 (Critical)  
**Description**: System generates round-robin schedules where each player plays every other player exactly once.

**Requirements**:
- FR-2.1: Support round-robin tournament format
- FR-2.2: Generate N-1 rounds for N players
- FR-2.3: Each player plays exactly (N-1) matches
- FR-2.4: No player has more than one match per round
- FR-2.5: Schedule persists to disk for recovery
- FR-2.6: Assign referee to each match from available referee pool

**Acceptance Criteria**:
- ✅ Correct number of matches: N*(N-1)/2
- ✅ No duplicate pairings
- ✅ Fair distribution across rounds
- ✅ Schedule generation completes in <5 seconds for up to 20 players

#### FR-3: Match Orchestration
**Priority**: P0 (Critical)  
**Description**: Referee agents coordinate match play between two players.

**Requirements**:
- FR-3.1: Send invitations to both players
- FR-3.2: Collect acceptance/rejection responses
- FR-3.3: Request moves from both players simultaneously
- FR-3.4: Validate moves according to game rules
- FR-3.5: Apply moves to game state
- FR-3.6: Determine round/match winners
- FR-3.7: Report final result to League Manager
- FR-3.8: Handle timeouts with retry logic (max 3 attempts)

**Acceptance Criteria**:
- ✅ Match completes within 2 minutes for Even/Odd game
- ✅ All moves validated before application
- ✅ Winner correctly determined
- ✅ Result reported to League Manager
- ✅ Graceful handling of player timeouts

#### FR-4: Game Play (Even/Odd)
**Priority**: P0 (Critical)  
**Description**: Implement Even/Odd game according to specifications.

**Game Rules**:
1. Two players choose "even" or "odd" (must choose different parities)
2. Both players simultaneously show 1-5 fingers
3. Sum the fingers
4. Player whose choice matches the sum's parity wins the round
5. Best of 3 rounds wins the match

**Requirements**:
- FR-4.1: Validate parity choices (must differ between players)
- FR-4.2: Validate finger counts (1-5 inclusive)
- FR-4.3: Calculate sum correctly
- FR-4.4: Determine parity (even/odd) of sum
- FR-4.5: Track rounds won by each player
- FR-4.6: First to 2 rounds wins the match
- FR-4.7: Record complete match history

**Acceptance Criteria**:
- ✅ All invalid moves rejected with clear error
- ✅ Winner correctly determined in all cases
- ✅ Draw handling (if applicable)
- ✅ Complete game state recorded

#### FR-5: Standings Management
**Priority**: P0 (Critical)  
**Description**: Track and update league standings based on match results.

**Scoring System**:
- Win: 3 points
- Draw: 1 point
- Loss: 0 points

**Requirements**:
- FR-5.1: Initialize standings when league starts
- FR-5.2: Update standings after each match
- FR-5.3: Track: matches played, wins, draws, losses, points
- FR-5.4: Calculate and assign ranks
- FR-5.5: Handle ties with appropriate tiebreaker rules
- FR-5.6: Persist standings to disk
- FR-5.7: Provide API to query current standings

**Acceptance Criteria**:
- ✅ Points calculated correctly for all match outcomes
- ✅ Ranks updated after each match
- ✅ Standings persist across system restarts
- ✅ Query response time <500ms

#### FR-6: Protocol Support
**Priority**: P0 (Critical)  
**Description**: Support both JSON-RPC 2.0 and League.v2 protocols.

**League.v2 Protocol Features**:
- Authentication tokens
- UTC timestamps
- Conversation IDs
- Structured error codes
- Retry support

**Requirements**:
- FR-6.1: Auto-detect protocol version from request
- FR-6.2: Support JSON-RPC 2.0 for backward compatibility
- FR-6.3: Support League.v2 with all enhanced features
- FR-6.4: Convert responses to appropriate protocol format
- FR-6.5: Validate protocol version compatibility

**Acceptance Criteria**:
- ✅ JSON-RPC 2.0 requests handled correctly
- ✅ League.v2 requests handled correctly
- ✅ Responses formatted according to request protocol
- ✅ Invalid protocol versions rejected

#### FR-7: Error Handling
**Priority**: P0 (Critical)  
**Description**: Comprehensive error handling with structured error codes.

**Error Categories**:
- E001-E010: Communication errors (retryable)
- E011-E020: Authentication/protocol errors (non-retryable)

**Requirements**:
- FR-7.1: All errors have unique error codes
- FR-7.2: Error messages include code, name, description, context
- FR-7.3: Retryable flag indicates if retry is recommended
- FR-7.4: Retry count and max retries included
- FR-7.5: Exponential backoff for retries (base: 2.0, max: 10s)
- FR-7.6: Jitter applied to retry delays (±25%)

**Acceptance Criteria**:
- ✅ All error scenarios covered
- ✅ Retryable errors eventually succeed or max out
- ✅ Non-retryable errors fail immediately
- ✅ Clear error messages aid debugging

#### FR-8: Data Persistence
**Priority**: P1 (High)  
**Description**: Persist all critical data to filesystem.

**Data Types**:
- Configuration files (JSON)
- League standings (JSON)
- Match results (JSON)
- Player history (JSON)
- Structured logs (JSONL)

**Requirements**:
- FR-8.1: All data stored in `SHARED/` directory
- FR-8.2: Atomic writes to prevent corruption
- FR-8.3: Structured file organization by entity type
- FR-8.4: JSON format for human readability
- FR-8.5: JSONL format for logs
- FR-8.6: Graceful handling of I/O errors

**Acceptance Criteria**:
- ✅ No data loss during normal operation
- ✅ Data readable after system restart
- ✅ Concurrent access handled safely
- ✅ Disk space errors handled gracefully

#### FR-9: Logging and Observability
**Priority**: P1 (High)  
**Description**: Comprehensive structured logging for all operations.

**Requirements**:
- FR-9.1: JSON Lines (JSONL) format
- FR-9.2: UTC timestamps on all log entries
- FR-9.3: Log levels: DEBUG, INFO, WARNING, ERROR
- FR-9.4: Context fields: agent_id, event, conversation_id, match_id
- FR-9.5: One log file per agent
- FR-9.6: Log rotation (optional, for production)

**Acceptance Criteria**:
- ✅ All significant events logged
- ✅ Logs parseable with `jq`
- ✅ Log files don't interfere with tests
- ✅ Performance impact <5%

### 3.2 Non-Functional Requirements

#### NFR-1: Performance
**Priority**: P1 (High)

**Requirements**:
- NFR-1.1: Match completion within 2 minutes
- NFR-1.2: Registration response within 1 second
- NFR-1.3: Standings query within 500ms
- NFR-1.4: System supports 20+ concurrent players
- NFR-1.5: Memory usage <500MB per agent

**Acceptance Criteria**:
- ✅ All timing requirements met in tests
- ✅ No memory leaks over extended operation

#### NFR-2: Reliability
**Priority**: P0 (Critical)

**Requirements**:
- NFR-2.1: System handles network timeouts gracefully
- NFR-2.2: Automatic retry for transient failures
- NFR-2.3: Graceful degradation when components fail
- NFR-2.4: Data integrity maintained during errors
- NFR-2.5: No catastrophic failures

**Acceptance Criteria**:
- ✅ Integration tests pass consistently
- ✅ Error scenarios tested and handled
- ✅ No data corruption in failure scenarios

#### NFR-3: Maintainability
**Priority**: P1 (High)

**Requirements**:
- NFR-3.1: Modular architecture with clear separation of concerns
- NFR-3.2: Comprehensive inline documentation
- NFR-3.3: Type hints throughout codebase
- NFR-3.4: Consistent code style
- NFR-3.5: Architecture and design documents
- NFR-3.6: Clear README with setup instructions

**Acceptance Criteria**:
- ✅ New developer can set up system in <15 minutes
- ✅ All modules have docstrings
- ✅ Type hints on all functions
- ✅ Documentation up to date

#### NFR-4: Extensibility
**Priority**: P1 (High)

**Requirements**:
- NFR-4.1: New games added without modifying core protocol
- NFR-4.2: New strategies added without system changes
- NFR-4.3: Game interface clearly defined
- NFR-4.4: Plugin-like architecture for games
- NFR-4.5: Configuration-driven agent setup

**Acceptance Criteria**:
- ✅ At least one game (Even/Odd) working
- ✅ GameInterface abstract class defined
- ✅ Example of adding new game documented
- ✅ Configuration files for all agents

#### NFR-5: Testability
**Priority**: P0 (Critical)

**Requirements**:
- NFR-5.1: Unit tests for all core components
- NFR-5.2: Integration tests for full workflows
- NFR-5.3: Test coverage >80%
- NFR-5.4: All tests pass consistently
- NFR-5.5: Tests run in <30 seconds
- NFR-5.6: Mock infrastructure for isolated testing

**Acceptance Criteria**:
- ✅ 168 tests, 100% pass rate
- ✅ SDK coverage >90%
- ✅ No flaky tests
- ✅ Tests documented in TESTING.md

#### NFR-6: Security
**Priority**: P1 (High)

**Requirements**:
- NFR-6.1: Token-based authentication
- NFR-6.2: Tokens cryptographically random (128-bit entropy)
- NFR-6.3: Token expiration enforcement
- NFR-6.4: No hardcoded credentials
- NFR-6.5: Configuration files separate from code
- NFR-6.6: Agent type verification from tokens

**Acceptance Criteria**:
- ✅ All operations require valid tokens
- ✅ Expired tokens rejected
- ✅ No secrets in code repository
- ✅ Token collision probability negligible

---

## 4. Technical Specifications

### 4.1 Architecture

**Pattern**: Microservices with independent agent processes  
**Communication**: HTTP/JSON-RPC over TCP/IP  
**Data Storage**: File-based JSON storage  
**Language**: Python 3.10+  
**Framework**: Flask for HTTP servers

### 4.2 System Components

1. **League Manager** (Port 8000)
   - Player/referee registration
   - Match scheduling
   - Standings management
   - Result aggregation

2. **Referee Agent** (Port 8120+)
   - Match orchestration
   - Move validation
   - Game rule enforcement
   - Result reporting

3. **Player Agent** (Port 8101+)
   - Match participation
   - Strategy execution
   - Move submission

4. **Shared SDK** (Python package)
   - Protocol implementation
   - Authentication
   - Error handling
   - Data repositories
   - Configuration management

### 4.3 Data Models

**Configuration**: JSON files in `SHARED/config/`  
**Runtime Data**: JSON files in `SHARED/data/`  
**Logs**: JSONL files in `SHARED/logs/`

### 4.4 Network Protocols

**Primary**: League.v2 protocol (enhanced)  
**Fallback**: JSON-RPC 2.0 (legacy)  
**Transport**: HTTP/1.1  
**Format**: JSON

### 4.5 Deployment

**Environment**: Single machine (localhost)  
**Process Model**: Independent Python processes  
**Port Allocation**: 8000-8199  
**Startup Order**: League Manager → Referees → Players

---

## 5. User Stories

### Epic 1: Agent Registration

**US-1.1**: As a player agent, I want to register with the league so that I can participate in matches.  
**Acceptance**: Receive authentication token, appear in player registry

**US-1.2**: As a referee agent, I want to register with supported games so that I can orchestrate matches.  
**Acceptance**: Receive authentication token, be available for match assignment

**US-1.3**: As the league manager, I want to validate registrations so that only authorized agents participate.  
**Acceptance**: Reject duplicate registrations, generate unique tokens

### Epic 2: Match Execution

**US-2.1**: As a referee, I want to invite players to a match so that the game can begin.  
**Acceptance**: Both players receive and accept invitations

**US-2.2**: As a player, I want to receive move requests so that I can make strategic decisions.  
**Acceptance**: Receive game state, respond with valid move

**US-2.3**: As a referee, I want to validate moves so that game rules are enforced.  
**Acceptance**: Invalid moves rejected, valid moves applied

**US-2.4**: As a referee, I want to determine winners so that match results are accurate.  
**Acceptance**: Correct winner identified, result reported to league

### Epic 3: League Standings

**US-3.1**: As the league manager, I want to update standings after each match so that rankings are current.  
**Acceptance**: Points awarded correctly, ranks updated

**US-3.2**: As a user, I want to query standings so that I can see current rankings.  
**Acceptance**: Standings returned with all relevant statistics

**US-3.3**: As the system, I want to persist standings so that data survives restarts.  
**Acceptance**: Standings loaded from disk on startup

### Epic 4: System Monitoring

**US-4.1**: As a developer, I want structured logs so that I can debug issues.  
**Acceptance**: All events logged with context, parseable with jq

**US-4.2**: As a system administrator, I want to track match history so that I can audit results.  
**Acceptance**: All matches stored with complete game history

**US-4.3**: As a researcher, I want access to match data so that I can analyze agent behavior.  
**Acceptance**: Match results in structured JSON format

---

## 6. Constraints and Assumptions

### 6.1 Constraints

1. **Platform**: Must run on macOS, Linux, and Windows
2. **Language**: Python 3.10+ only
3. **Network**: Localhost deployment (no remote access required)
4. **Storage**: File-based storage (no database required)
5. **Concurrency**: Synchronous HTTP (no WebSockets)
6. **Scale**: Support up to 20 concurrent players

### 6.2 Assumptions

1. All agents run on the same machine
2. Network is reliable (localhost)
3. Sufficient disk space for logs and data
4. Python 3.10+ installed
5. No malicious agents (trusted environment)
6. Single league active at a time

### 6.3 Dependencies

- Flask ≥3.0.0 (HTTP server)
- Requests ≥2.31.0 (HTTP client)
- Pytest ≥7.4.0 (Testing)
- Python standard library (no exotic dependencies)

---

## 7. Success Criteria

### 7.1 Minimum Viable Product (MVP)

- ✅ All three agent types operational
- ✅ Complete Even/Odd game implementation
- ✅ Round-robin tournament execution
- ✅ Accurate standings calculation
- ✅ Both protocols supported
- ✅ Comprehensive test suite
- ✅ Documentation complete

### 7.2 Release Criteria

- ✅ All tests passing (168/168)
- ✅ Code coverage >80%
- ✅ Documentation reviewed and approved
- ✅ Installation tested on clean environment
- ✅ Integration tests pass consistently
- ✅ Performance requirements met
- ✅ Security review completed

### 7.3 Quality Gates

1. **Code Quality**
   - ✅ Type hints on all functions
   - ✅ Docstrings on all modules/classes/functions
   - ✅ No linter errors
   - ✅ Consistent code style

2. **Testing**
   - ✅ Unit test coverage >90% for SDK
   - ✅ Integration tests for all workflows
   - ✅ All edge cases tested
   - ✅ Error scenarios covered

3. **Documentation**
   - ✅ README with quick start
   - ✅ Architecture document
   - ✅ Design document
   - ✅ Testing guide
   - ✅ API documentation in code

---

## 8. Future Enhancements

### 8.1 Phase 2 Features (Out of Scope for v1.0)

- Multiple concurrent matches
- ELO rating system
- Tournament brackets (single elimination)
- WebSocket support for real-time updates
- Web UI for league visualization
- Database backend (PostgreSQL)
- Docker containerization

### 8.2 Additional Games

- Rock-Paper-Scissors
- Tic-Tac-Toe
- Connect Four
- Simplified Poker
- Checkers

### 8.3 Performance Optimizations

- Asynchronous HTTP with aiohttp
- In-memory caching with periodic flush
- Connection pooling
- Protocol Buffers instead of JSON

---

## 9. Risk Assessment

### 9.1 Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| File I/O errors | Medium | High | Atomic writes, error handling, backups |
| Network timeouts | Medium | Medium | Retry logic, exponential backoff |
| Token collisions | Very Low | High | 128-bit entropy, collision detection |
| Process crashes | Low | Medium | Graceful shutdown, state persistence |
| Memory leaks | Low | Medium | Regular testing, monitoring |

### 9.2 Project Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Scope creep | Medium | Medium | Clear requirements, MVP focus |
| Documentation debt | Medium | High | Doc-as-you-go approach |
| Test coverage gaps | Low | High | TDD approach, coverage monitoring |
| Complex setup | Low | Medium | Comprehensive README, scripts |

---

## 10. Acceptance and Approval

### 10.1 Acceptance Criteria

This product is considered complete when:

1. ✅ All functional requirements implemented
2. ✅ All non-functional requirements met
3. ✅ Test suite passes with >80% coverage
4. ✅ Documentation complete and reviewed
5. ✅ Installation verified on clean system
6. ✅ Security review completed
7. ✅ Performance benchmarks met

### 10.2 Approval Sign-off

**Product Owner**: Nitay C.  
**Date**: December 31, 2025  
**Status**: ✅ Approved for Submission

---

## 11. Appendices

### 11.1 Glossary

- **MCP**: Model Context Protocol
- **League.v2**: Enhanced protocol with authentication and conversation tracking
- **JSON-RPC 2.0**: Standard remote procedure call protocol
- **Round-robin**: Tournament format where each player plays every other player once
- **Auth Token**: Cryptographically random token for agent authentication
- **Conversation ID**: Unique identifier linking related messages
- **Game State**: Current state of a game including player positions, moves, scores

### 11.2 References

1. MCP Specification - `basics.pdf`
2. Project Structure Guidelines - `structure.pdf`
3. Message Format Specifications - `messages.pdf`
4. League Rules - `League and game rules.pdf`
5. Enhanced Protocol - `more league protocol.pdf`
6. Implementation Guidelines - `how to implement.pdf`
7. Testing Requirements - `scripts/test_league.pdf`

### 11.3 Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-12-31 | Nitay C. | Initial PRD for submission |

---

**Document Status**: Final  
**Last Updated**: December 31, 2025  
**Next Review**: N/A (Project Complete)

