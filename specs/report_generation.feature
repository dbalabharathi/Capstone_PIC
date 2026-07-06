Feature: Report Generation
  As a product intelligence system
  I want to generate complete executive reports in Markdown and JSON
  So that stakeholders receive consistent, structured intelligence

  Background:
    Given the report completeness checker is available

  Scenario: A complete report passes all checks
    Given a report with all required JSON keys present
    And the Markdown contains all required section headings
    When report completeness is checked
    Then the report passes

  Scenario: Report missing executive_summary fails JSON check
    Given a report with executive_summary missing from JSON
    When report completeness is checked
    Then the JSON check fails
    And the issue mentions "executive_summary"

  Scenario: Report missing Sentiment heading fails Markdown check
    Given a valid JSON report
    And Markdown that omits the Sentiment section
    When report completeness is checked
    Then the Markdown check fails
    And the issue mentions "Sentiment"

  Scenario: Sentiment score outside 0-1 range fails
    Given a report where sentiment score is 1.5
    When report completeness is checked
    Then the JSON check fails
    And the issue mentions "sentiment.score"

  Scenario: Empty recommendations list fails
    Given a report with an empty recommendations list
    When report completeness is checked
    Then the JSON check fails
    And the issue mentions "recommendations"

  Scenario: competitive_position may be null when no comparison was run
    Given a complete report where competitive_position is null
    When report completeness is checked
    Then the report passes

  Scenario: Overall completeness meets SRS target
    Given the standard sample report
    When the report checker runs
    Then report completeness is 100 percent
