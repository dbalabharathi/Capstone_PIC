Feature: Spec Extraction
  As a product intelligence system
  I want to extract structured specifications from product pages
  So that downstream agents have accurate, grounded data to work with

  Background:
    Given the spec extraction evaluator is available

  Scenario: Extracts a known sensor field from page text
    Given a model output with sensor "1/1.8 inch Progressive CMOS"
    And ground truth sensor is "1/1.8 inch Progressive CMOS"
    When spec accuracy is evaluated with exact match
    Then the sensor field is correct

  Scenario: Marks missing GPS as unknown — not null
    Given a model output with gps "unknown"
    And ground truth gps is "unknown"
    When spec accuracy is evaluated with exact match
    Then the gps field is correct

  Scenario: Rejects a null field value as incorrect
    Given a model output with wifi "unknown"
    And ground truth wifi is "Wi-Fi 5 2.4/5 GHz"
    When spec accuracy is evaluated with exact match
    Then the wifi field is incorrect

  Scenario: Overall accuracy meets SRS target across fixture set
    Given the standard spec extraction fixtures
    When the spec evaluator runs with exact-match scoring
    Then spec accuracy is at least 95 percent
