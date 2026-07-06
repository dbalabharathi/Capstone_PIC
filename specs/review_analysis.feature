Feature: Review Analysis
  As a product intelligence system
  I want to extract structured sentiment from customer reviews
  So that agents can report on product reception accurately

  Background:
    Given the sentiment evaluator is available

  Scenario: Sentiment score falls within expected range
    Given a sentiment prediction with score 0.74
    And ground truth sentiment score range is 0.65 to 0.85
    When sentiment accuracy is evaluated
    Then the score check passes

  Scenario: Positive theme coverage meets 2/3 threshold
    Given a sentiment prediction with positive themes "image quality, easy setup, night vision"
    And ground truth must include positive keywords "image, night"
    When sentiment accuracy is evaluated
    Then the positive theme coverage passes

  Scenario: Negative theme coverage meets 2/3 threshold
    Given a sentiment prediction with negative themes "no wifi, app slow"
    And ground truth must include negative keywords "wifi, app"
    When sentiment accuracy is evaluated
    Then the negative theme coverage passes

  Scenario: Score outside expected range fails
    Given a sentiment prediction with score 0.30
    And ground truth sentiment score range is 0.65 to 0.85
    When sentiment accuracy is evaluated
    Then the score check fails

  Scenario: Overall sentiment accuracy meets SRS target
    Given the standard sentiment fixtures
    When the sentiment evaluator runs against fixtures
    Then sentiment accuracy is at least 90 percent
