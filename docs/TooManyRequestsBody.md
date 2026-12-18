# TooManyRequestsBody

Too many requests response

## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**error** | **str** | Error message | 
**timestamp** | **datetime** | Timestamp of the error | 

## Example

```python
from verity471.models.too_many_requests_body import TooManyRequestsBody

# TODO update the JSON string below
json = "{}"
# create an instance of TooManyRequestsBody from a JSON string
too_many_requests_body_instance = TooManyRequestsBody.from_json(json)
# print the JSON string representation of the object
print(TooManyRequestsBody.to_json())

# convert the object into a dict
too_many_requests_body_dict = too_many_requests_body_instance.to_dict()
# create an instance of TooManyRequestsBody from a dict
too_many_requests_body_from_dict = TooManyRequestsBody.from_dict(too_many_requests_body_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


