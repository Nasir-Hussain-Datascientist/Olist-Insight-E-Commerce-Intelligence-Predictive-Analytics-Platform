# Test results

Total **60** | passed **60** | failed **0** | errors **0** | 74.7s

| Test | Status |
|---|---|
| `test_all_queries_execute_and_return_rows (test_data_and_sql.TestSQLSuite.test_all_queries_execute_and_return_rows)` | PASS |
| `test_at_least_40_queries_in_5_files (test_data_and_sql.TestSQLSuite.test_at_least_40_queries_in_5_files)` | PASS |
| `test_cohort_month0_is_100pct (test_data_and_sql.TestSQLSuite.test_cohort_month0_is_100pct)` | PASS |
| `test_reconciliation_validations_pass (test_data_and_sql.TestSQLSuite.test_reconciliation_validations_pass)` | PASS |
| `test_sql_monthly_revenue_sums_to_kpi (test_data_and_sql.TestSQLSuite.test_sql_monthly_revenue_sums_to_kpi)` | PASS |
| `test_sql_uses_required_constructs (test_data_and_sql.TestSQLSuite.test_sql_uses_required_constructs)` | PASS |
| `test_data_dictionary_covers_everything (test_data_and_sql.TestWarehouse.test_data_dictionary_covers_everything)` | PASS |
| `test_dq_report_complete (test_data_and_sql.TestWarehouse.test_dq_report_complete)` | PASS |
| `test_foreign_keys_clean (test_data_and_sql.TestWarehouse.test_foreign_keys_clean)` | PASS |
| `test_independent_revenue_kpi (test_data_and_sql.TestWarehouse.test_independent_revenue_kpi)` | PASS |
| `test_indexes_and_constraints_exist (test_data_and_sql.TestWarehouse.test_indexes_and_constraints_exist)` | PASS |
| `test_late_flag_consistent_with_dates (test_data_and_sql.TestWarehouse.test_late_flag_consistent_with_dates)` | PASS |
| `test_money_reconciles_to_raw_files (test_data_and_sql.TestWarehouse.test_money_reconciles_to_raw_files)` | PASS |
| `test_no_invalid_money_or_time (test_data_and_sql.TestWarehouse.test_no_invalid_money_or_time)` | PASS |
| `test_one_latest_review_per_order (test_data_and_sql.TestWarehouse.test_one_latest_review_per_order)` | PASS |
| `test_primary_keys_unique (test_data_and_sql.TestWarehouse.test_primary_keys_unique)` | PASS |
| `test_raw_files_untouched_manifest (test_data_and_sql.TestWarehouse.test_raw_files_untouched_manifest)` | PASS |
| `test_row_counts_match_raw (test_data_and_sql.TestWarehouse.test_row_counts_match_raw)` | PASS |
| `test_backtest_uses_only_post_initial_weeks (test_models_and_pipeline.TestForecastValidation.test_backtest_uses_only_post_initial_weeks)` | PASS |
| `test_metrics_and_intervals (test_models_and_pipeline.TestForecastValidation.test_metrics_and_intervals)` | PASS |
| `test_handover_model_beats_chance_out_of_time (test_models_and_pipeline.TestModelIntegrity.test_handover_model_beats_chance_out_of_time)` | PASS |
| `test_handover_model_excludes_outcome_and_review (test_models_and_pipeline.TestModelIntegrity.test_handover_model_excludes_outcome_and_review)` | PASS |
| `test_low_review_model_never_uses_review_fields (test_models_and_pipeline.TestModelIntegrity.test_low_review_model_never_uses_review_fields)` | PASS |
| `test_metric_tables_valid (test_models_and_pipeline.TestModelIntegrity.test_metric_tables_valid)` | PASS |
| `test_nlp_validation_reported_vs_baseline (test_models_and_pipeline.TestModelIntegrity.test_nlp_validation_reported_vs_baseline)` | PASS |
| `test_predictions_are_out_of_sample_only (test_models_and_pipeline.TestModelIntegrity.test_predictions_are_out_of_sample_only)` | PASS |
| `test_purchase_model_has_no_post_purchase_features (test_models_and_pipeline.TestModelIntegrity.test_purchase_model_has_no_post_purchase_features)` | PASS |
| `test_purchase_model_limitation_is_recorded_honestly (test_models_and_pipeline.TestModelIntegrity.test_purchase_model_limitation_is_recorded_honestly)` | PASS |
| `test_satisfaction_model_beats_delay_only_baseline (test_models_and_pipeline.TestModelIntegrity.test_satisfaction_model_beats_delay_only_baseline)` | PASS |
| `test_segments_partition_customers (test_models_and_pipeline.TestModelIntegrity.test_segments_partition_customers)` | PASS |
| `test_splits_chronological_and_disjoint (test_models_and_pipeline.TestModelIntegrity.test_splits_chronological_and_disjoint)` | PASS |
| `test_bi_csv_totals_match_warehouse (test_models_and_pipeline.TestPipelineAndReproducibility.test_bi_csv_totals_match_warehouse)` | PASS |
| `test_dax_measure_count_and_reference_values (test_models_and_pipeline.TestPipelineAndReproducibility.test_dax_measure_count_and_reference_values)` | PASS |
| `test_expected_files_exist_and_nonempty (test_models_and_pipeline.TestPipelineAndReproducibility.test_expected_files_exist_and_nonempty)` | PASS |
| `test_figures_and_bi_assets (test_models_and_pipeline.TestPipelineAndReproducibility.test_figures_and_bi_assets)` | PASS |
| `test_no_secrets_in_repo (test_models_and_pipeline.TestPipelineAndReproducibility.test_no_secrets_in_repo)` | PASS |
| `test_seeded_model_is_reproducible (test_models_and_pipeline.TestPipelineAndReproducibility.test_seeded_model_is_reproducible)` | PASS |
| `test_segmentation_is_reproducible (test_models_and_pipeline.TestPipelineAndReproducibility.test_segmentation_is_reproducible)` | PASS |
| `test_warehouse_rebuild_is_deterministic (test_models_and_pipeline.TestPipelineAndReproducibility.test_warehouse_rebuild_is_deterministic)` | PASS |
| `test_checker_arithmetic (test_unit.TestEtlHelpers.test_checker_arithmetic)` | PASS |
| `test_dim_date (test_unit.TestEtlHelpers.test_dim_date)` | PASS |
| `test_norm_text (test_unit.TestEtlHelpers.test_norm_text)` | PASS |
| `test_sql_parser (test_unit.TestEtlHelpers.test_sql_parser)` | PASS |
| `test_ets_tracks_linear_trend (test_unit.TestForecastMethods.test_ets_tracks_linear_trend)` | PASS |
| `test_naive_snaive_drift (test_unit.TestForecastMethods.test_naive_snaive_drift)` | PASS |
| `test_rolling_origin_never_uses_future (test_unit.TestForecastMethods.test_rolling_origin_never_uses_future)` | PASS |
| `test_score_metrics (test_unit.TestForecastMethods.test_score_metrics)` | PASS |
| `test_shapes_and_finite (test_unit.TestForecastMethods.test_shapes_and_finite)` | PASS |
| `test_delivery_exactly_at_purchase_is_excluded (test_unit.TestLeakageSafeHistory.test_delivery_exactly_at_purchase_is_excluded)` | PASS |
| `test_future_label_change_does_not_alter_earlier_feature (test_unit.TestLeakageSafeHistory.test_future_label_change_does_not_alter_earlier_feature)` | PASS |
| `test_groups_are_independent (test_unit.TestLeakageSafeHistory.test_groups_are_independent)` | PASS |
| `test_haversine_sao_paulo_rio (test_unit.TestLeakageSafeHistory.test_haversine_sao_paulo_rio)` | PASS |
| `test_recent_window_mean (test_unit.TestLeakageSafeHistory.test_recent_window_mean)` | PASS |
| `test_uses_only_deliveries_before_purchase (test_unit.TestLeakageSafeHistory.test_uses_only_deliveries_before_purchase)` | PASS |
| `test_clean_accents_urls_repeats (test_unit.TestNLP.test_clean_accents_urls_repeats)` | PASS |
| `test_lexicon_negation (test_unit.TestNLP.test_lexicon_negation)` | PASS |
| `test_stopwords_removed (test_unit.TestNLP.test_stopwords_removed)` | PASS |
| `test_best_threshold_in_range (test_unit.TestSplitsAndMetrics.test_best_threshold_in_range)` | PASS |
| `test_chrono_split_is_ordered_and_disjoint (test_unit.TestSplitsAndMetrics.test_chrono_split_is_ordered_and_disjoint)` | PASS |
| `test_metrics_known_confusion (test_unit.TestSplitsAndMetrics.test_metrics_known_confusion)` | PASS |