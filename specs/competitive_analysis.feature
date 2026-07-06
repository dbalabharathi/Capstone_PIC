Feature: Competitive Analysis
  As a product intelligence system
  I want to compare product specifications and identify gaps
  So that product teams receive actionable recommendations

  Background:
    Given the competitive analysis skill is available

  Scenario: Both unknown values produce a tie
    Given our product wifi is "unknown"
    And competitor wifi is "unknown"
    When competitive analysis runs
    Then the wifi winner is "tie"

  Scenario: Competitor with superior spec wins
    Given our product wifi is "Wi-Fi 5 2.4 GHz"
    And competitor wifi is "Wi-Fi 6 2.4/5 GHz"
    When competitive analysis runs
    Then the wifi winner is "theirs"

  Scenario: Our product with superior spec wins
    Given our product storage is "MicroSD up to 512 GB"
    And competitor storage is "MicroSD up to 256 GB"
    When competitive analysis runs
    Then the storage winner is "ours"

  Scenario: Gap analysis lists at least one entry
    Given our product lags on wifi and gps
    When competitive analysis runs
    Then gap_analysis has at least 1 entry

  Scenario: Recommendations list at least one entry
    Given our product lags on wifi and gps
    When competitive analysis runs
    Then recommendations has at least 1 entry

  Scenario: Full comparison output matches required schema
    Given the standard fixture products
    When competitive analysis runs
    Then the output contains our_product, competitor, comparison_matrix, gap_analysis, recommendations
