# Entity


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**activity** | [**Activity**](Activity.md) |  | 
**actor** | [**ActorObject**](ActorObject.md) |  | [optional] 
**id** | **str** | Unique identifier of the entity | 
**report** | [**Report**](Report.md) |  | [optional] 
**type** | [**EntityType**](EntityType.md) | The type of the entity | 
**value** | **str** | The value of the entity | 

## Example

```python
from verity471.models.entity import Entity

# TODO update the JSON string below
json = "{}"
# create an instance of Entity from a JSON string
entity_instance = Entity.from_json(json)
# print the JSON string representation of the object
print(Entity.to_json())

# convert the object into a dict
entity_dict = entity_instance.to_dict()
# create an instance of Entity from a dict
entity_from_dict = Entity.from_dict(entity_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


