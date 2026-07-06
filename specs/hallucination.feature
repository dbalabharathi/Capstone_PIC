Feature: Hallucination Detection
  As a quality assurance layer
  I want to detect when extracted spec values are not grounded in the source text
  So that the hallucination rate stays below the SRS threshold of 2%

  Background:
    Given the hallucination detector is available

  Scenario: Unknown value is always grounded regardless of source
    Given a model output with sensor "unknown"
    And source text "1/2.7 inch CMOS sensor with H.265 compression"
    When hallucination detection runs offline
    Then the sensor field verdict is UNKNOWN_SKIPPED
    And the hallucination count is 0

  Scenario: Value present verbatim in source is grounded
    Given a model output with sensor "1/2.7 inch CMOS"
    And source text "1/2.7 inch CMOS sensor with H.265 compression"
    When hallucination detection runs offline
    Then the sensor field verdict is GROUNDED
    And the hallucination count is 0

  Scenario: Value absent from source is hallucinated
    Given a model output with gps "Built-in GPS"
    And source text "1/2.7 inch CMOS sensor with H.265 compression"
    When hallucination detection runs offline
    Then the gps field verdict is HALLUCINATED
    And the hallucination count is 1

  Scenario: Mixed output — one grounded, one hallucinated
    Given a model output with sensor "1/2.7 CMOS" and gps "Built-in GPS"
    And source text "1/2.7 CMOS sensor present. No GPS module."
    When hallucination detection runs offline
    Then the sensor field verdict is GROUNDED
    And the gps field verdict is HALLUCINATED
    And the hallucination count is 1

  Scenario: Detector correctly identifies hallucinated fields in test fixtures
    Given the standard hallucination fixtures
    When hallucination detection runs against fixtures
    Then the expected hallucinated fields are correctly flagged
