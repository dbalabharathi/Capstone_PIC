Feature: Agent Trajectory Compliance
  As a system operator
  I want every agent to call its tools in the prescribed order
  So that outputs are always grounded in fetched/loaded data before being written

  Background:
    Given the trajectory evaluator is available

  Scenario: spec_agent calls fetch_url before save_spec
    Given a spec_agent trace with spans "tool.fetch_url, tool.save_spec, tool.gcs_write"
    When trajectory compliance is evaluated
    Then the spec_agent trajectory passes

  Scenario: spec_agent fails when fetch_url is missing
    Given a spec_agent trace with spans "tool.save_spec, tool.gcs_write"
    When trajectory compliance is evaluated
    Then the spec_agent trajectory fails
    And the violation mentions "fetch_url"

  Scenario: spec_agent fails when save_spec precedes fetch_url
    Given a spec_agent trace with spans "tool.save_spec, tool.fetch_url, tool.gcs_write"
    When trajectory compliance is evaluated
    Then the spec_agent trajectory fails
    And the violation mentions "fetch_url"

  Scenario: review_agent calls fetch_url before save_report
    Given a review_agent trace with spans "tool.fetch_url, tool.save_report, tool.gcs_write"
    When trajectory compliance is evaluated
    Then the review_agent trajectory passes

  Scenario: launch_agent calls fetch_url before save_product
    Given a launch_agent trace with spans "tool.fetch_url, tool.save_product, tool.gcs_write"
    When trajectory compliance is evaluated
    Then the launch_agent trajectory passes

  Scenario: Full pipeline with all agents compliant achieves 100% compliance
    Given all five agents run with compliant tool-call sequences
    When trajectory compliance is evaluated
    Then trajectory compliance is 100 percent
