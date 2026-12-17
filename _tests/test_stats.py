"""Tests for yrt.youtube.stats."""

# Standard library
import datetime as dt
from unittest.mock import patch

# Third-party
import pandas as pd
import pytest

# Local
from yrt.constants import STATUS_DELETED
from yrt.models import VideoStats
from yrt.youtube import stats

REF_DATE = dt.datetime(2024, 1, 15, 12, tzinfo=dt.UTC)


def _histo(video_ids: list[str]) -> pd.DataFrame:
    """Build stats.csv-like data released one week before REF_DATE, empty w1 columns read back as float64."""
    return pd.DataFrame(
        {
            'video_id': video_ids,
            'release_date': ['2024-01-08T10:00:00+00:00'] * len(video_ids),
            'status': ['public'] * len(video_ids),
            'views_w1': [float('nan')] * len(video_ids),
            'likes_w1': [float('nan')] * len(video_ids),
            'comments_w1': [float('nan')] * len(video_ids),
        }
    )


@pytest.mark.unit
def test_weekly_stats_all_videos_deleted() -> None:
    """A batch where every video has no stats (deleted / private) leaves NA instead of crashing (issue 181)."""
    with patch.object(stats, 'get_stats', return_value=[VideoStats('a', latest_status=STATUS_DELETED)]):
        result = stats.weekly_stats(None, _histo(['a']), 1, ref_date=REF_DATE)

    assert result.views_w1.isna().all()
    assert result.status.tolist() == [STATUS_DELETED]
    assert str(result.views_w1.dtype) == 'Int64'


@pytest.mark.unit
def test_weekly_stats_fills_week_columns() -> None:
    """Stats returned by the API land in the week columns as Int64."""
    returned = [VideoStats('a', views=10, likes=2, comments=1), VideoStats('b', latest_status=STATUS_DELETED)]
    with patch.object(stats, 'get_stats', return_value=returned):
        result = stats.weekly_stats(None, _histo(['a', 'b']), 1, ref_date=REF_DATE)

    assert result.views_w1.tolist() == [10, pd.NA]
    assert result.likes_w1.tolist() == [2, pd.NA]
    assert 'views' not in result.columns
