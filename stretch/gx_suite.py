from lib.db import STATUSES


def check(rows):
    """Nhận các hàng mẫu trong phạm vi Q03–Q05.
    Trả success boolean của GX Checkpoint.
    Xét cả số tiền sai kiểu và khóa ghép.
    Hai hàng trùng một khóa tạo 1 nhóm lỗi.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch3 s20–s31.
    """
    import great_expectations as gx
    import pandas as pd

    if not rows:
        return False
    data = pd.DataFrame(rows)
    data["_customer_present"] = [isinstance(row.get("customer_id"), str)
                                 and bool(row["customer_id"].strip()) for row in rows]
    data["_amount_valid"] = [type(row.get("amount_vnd")) is int and row["amount_vnd"] >= 0
                             for row in rows]
    context = gx.get_context(mode="ephemeral")
    source = context.data_sources.add_pandas("orders_source")
    asset = source.add_dataframe_asset("orders")
    batch = asset.add_batch_definition_whole_dataframe("orders_batch")
    suite = context.suites.add(gx.ExpectationSuite(name="orders_quality"))
    for column in ("_customer_present", "_amount_valid"):
        suite.add_expectation(gx.expectations.ExpectColumnValuesToBeInSet(column=column, value_set=[True]))
    suite.add_expectation(gx.expectations.ExpectColumnValuesToNotBeNull(column="status"))
    suite.add_expectation(gx.expectations.ExpectColumnValuesToBeInSet(column="status", value_set=list(STATUSES)))
    suite.add_expectation(gx.expectations.ExpectCompoundColumnsToBeUnique(column_list=["order_id", "source_seq"]))
    definition = context.validation_definitions.add(gx.ValidationDefinition(name="orders_validation",
                                                                           data=batch, suite=suite))
    checkpoint = context.checkpoints.add(gx.Checkpoint(name="orders_gate",
                                                      validation_definitions=[definition], actions=[]))
    return bool(checkpoint.run(batch_parameters={"dataframe": data}).success)
