{#
  The metric dimension, published from the metric_catalogue seed: what each metric is, how it is
  shown and which way is better. Grain: (metric_id, entity).
#}

with import_metric_catalogue as (
    select * from {{ ref('metric_catalogue') }}
)

select
    metric_id,
    entity,
    label_i18n_key,
    description,
    computation_kind,
    format,
    metric_group,
    metric_group_order,
    metric_order,
    is_key_metric,
    direction,
    interpretation
from import_metric_catalogue
